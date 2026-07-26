"""Independent M10 CompactProtocol V3 mock and real-backend canary runner."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from llm.config import LLMConfig, create_backend
from llm.models import LLMMessage, LLMRequest
from protocol.binary_frame import _HEADER
from protocol.compact_v2 import CompactProtocolV2
from protocol.compact_v3 import CompactProtocolV3
from protocol.session_registry import canonical, public_value
from runtime.prompt_compiler import compile_executor_prompt, compile_safe_executor_prompt, prompt_semantic_coverage, semantic_hash


GROUPS = ("C1", "C2", "C3", "C4")
UNAVAILABLE = "unavailable"
FLOW = ("Planner", "Retriever", "Executor", "Summarizer")


@dataclass(frozen=True)
class PublicTask:
    dataset: str
    group_id: str
    task_id: str
    function_name: str
    signature: str
    description: str

    def semantic(self, state: dict[str, Any], memory: list[dict[str, Any]]) -> dict[str, Any]:
        """Return the canonical public object shared by all experiment groups."""
        value = {
            "task": {
                "task_id": self.task_id,
                "function_name": self.function_name,
                "signature": self.signature,
                "description": self.description,
            },
            "state": state,
            "memory": memory,
        }
        public_value(value)
        return value


class LlamaTokenCounter:
    """Use a local Llama tokenizer only; never approximate missing token counts."""

    def __init__(self) -> None:
        self.source = UNAVAILABLE
        self._tokenizer = None
        path = os.getenv("M10_TOKENIZER_PATH")
        if not path:
            return
        try:
            from transformers import AutoTokenizer

            self._tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
            self.source = "llama_3_1_8b_local"
        except (ImportError, OSError, ValueError):
            self._tokenizer = None

    def count(self, text: str) -> int | str:
        """Return the real tokenizer count or an explicit unavailable marker."""
        if self._tokenizer is None:
            return UNAVAILABLE
        return len(self._tokenizer.encode(text, add_special_tokens=False))


def load_sequences(root: Path) -> dict[str, list[PublicTask]]:
    """Load the existing two-by-five public related-task manifests."""
    result: dict[str, list[PublicTask]] = {}
    for dataset, filename in (
        ("mbpp", "mbpp_selected_groups.json"),
        ("humaneval", "humaneval_selected_groups.json"),
    ):
        manifest = json.loads((root / "datasets" / "manifests" / filename).read_text(encoding="utf-8"))
        processed = root / "datasets" / "processed" / ("mbpp" if dataset == "mbpp" else "humaneval_plus")
        data_file = processed / ("mbpp_tasks.jsonl" if dataset == "mbpp" else "humaneval_plus_tasks.jsonl")
        task_data = {
            row["task_id"]: row
            for row in (json.loads(line) for line in data_file.read_text(encoding="utf-8").splitlines() if line)
        }
        tasks: list[PublicTask] = []
        for group in manifest["groups"]:
            functions = group["expected_function_names"]
            tasks.extend(
                PublicTask(
                    dataset,
                    group["group_id"],
                    task_id,
                    functions[index],
                    task_data[task_id]["signature"],
                    task_data[task_id]["task_description"],
                )
                for index, task_id in enumerate(group["task_ids"])
            )
        if len(tasks) != 10:
            raise ValueError("M10 requires ten public tasks per dataset sequence")
        result[dataset] = tasks
    return result


def _private_task_lookup(root: Path, dataset: str) -> dict[str, dict[str, Any]]:
    """Load local private evaluation bundles only inside the runner process."""
    filename = "mbpp_tasks.jsonl" if dataset == "mbpp" else "humaneval_plus_tasks.jsonl"
    directory = "mbpp" if dataset == "mbpp" else "humaneval_plus"
    path = root / "datasets" / "processed" / directory / filename
    return {row["task_id"]: row for row in (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line)}


def _sum_token(values: list[int | str]) -> int | str:
    return sum(values) if all(isinstance(value, int) for value in values) else UNAVAILABLE


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git(*args: str) -> str:
    import subprocess

    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def task_plan_hash_by_dataset(datasets: dict[str, list[PublicTask]], *, seeds: list[int], groups: tuple[str, ...] = GROUPS) -> str:
    plan = [
        {
            "dataset": task.dataset,
            "group_id": task.group_id,
            "task_id": task.task_id,
            "function_name": task.function_name,
            "signature": task.signature,
            "round_index": index + 1,
        }
        for _dataset, tasks in sorted(datasets.items())
        for index, task in enumerate(tasks)
        for _group in [None]
    ]
    value = {"seeds": seeds, "groups": list(groups), "datasets": sorted(datasets), "tasks": plan}
    return _sha256_bytes(canonical(value).encode("utf-8"))


def task_plan_hash(tasks: list[PublicTask], *, seeds: list[int], groups: tuple[str, ...] = GROUPS) -> str:
    return task_plan_hash_by_dataset({tasks[0].dataset: tasks}, seeds=seeds, groups=groups)


def tokenizer_metadata_hash(tokenizer: LlamaTokenCounter) -> str:
    value = {"tokenizer_source": tokenizer.source, "required_family": "Llama-3.1-8B"}
    return _sha256_bytes(canonical(value).encode("utf-8"))


def _text_messages(semantic: dict[str, Any]) -> list[str]:
    compact = canonical(semantic)
    return [
        "Planner to Retriever: " + compact,
        "Retriever to Executor: " + compact,
        "Executor to Summarizer: " + compact,
    ]


def _detail(
    category: str,
    label: str,
    byte_count: int,
    *,
    sender: str = "Planner",
    receiver: str = "Executor",
    reference_type: str = "none",
    reference_id: int = 0,
    registration_required: bool = False,
    receiver_already_known: bool = False,
    control_plane_bytes: int | None = None,
    data_plane_bytes: int | None = None,
    duplicate_registration_bytes: int = 0,
    sequence_registry_hit: bool = False,
) -> dict[str, Any]:
    control = byte_count if control_plane_bytes is None and category in {"handshake", "task_registration", "capability_registration", "schema_registration", "memory_reference"} else (control_plane_bytes or 0)
    data = byte_count if data_plane_bytes is None and category in {"text_message", "action_frame", "state_full", "state_delta"} else (data_plane_bytes or 0)
    return {
        "category": category,
        "label": label,
        "bytes": byte_count,
        "message_type": category,
        "sender": sender,
        "receiver": receiver,
        "reference_type": reference_type,
        "reference_id": reference_id,
        "registration_required": registration_required,
        "receiver_already_known": receiver_already_known,
        "actual_wire_bytes": byte_count,
        "control_plane_bytes": control,
        "data_plane_bytes": data,
        "duplicate_registration_bytes": duplicate_registration_bytes,
        "sequence_registry_hit": sequence_registry_hit,
    }


def run_sequence(
    tasks: list[PublicTask],
    *,
    root: Path | None = None,
    group: str,
    seed: int,
    experiment_id: str,
    backend_name: str,
    max_tokens: int,
    token_counter: LlamaTokenCounter,
) -> list[dict[str, Any]]:
    """Run one fair ten-round logical sequence without private evaluation data."""
    if group not in GROUPS:
        raise ValueError("unknown M10 group")
    if backend_name == "openai_compatible" and token_counter.source == UNAVAILABLE:
        raise ValueError("M10 real-backend mode requires M10_TOKENIZER_PATH")
    started = time.perf_counter()
    backend = create_backend(LLMConfig.from_env()) if backend_name == "openai_compatible" else create_backend(LLMConfig(backend="mock"))
    v2 = CompactProtocolV2() if group == "C2" else None
    v2_capability = None
    handshake = b""
    if v2 is not None:
        v2_capability = v2.register_capability("executor", "execute public semantic object", ("execute",))
        handshake = v2.begin_sequence(("compact_protocol_v2",))
    v3 = CompactProtocolV3(scope=(tasks[0].dataset, "two-groups", seed, experiment_id)) if group in {"C3", "C4"} else None
    if v3 is not None:
        handshake = v3.begin_sequence()
    records: list[dict[str, Any]] = []
    memory = [{"summary": "reuse public boundary checks", "provenance": "selected-group-manifest"}]
    private_tasks = _private_task_lookup(root, tasks[0].dataset) if root and backend_name == "openai_compatible" else {}
    for round_index, task in enumerate(tasks, 1):
        state = {"phase": "generation", "progress_code": round_index, "retry_count": 0, "error_code": "none"}
        semantic = task.semantic(state, memory)
        expected_hash = semantic_hash(semantic)
        text_messages: list[str] = []
        message_details: list[dict[str, Any]] = []
        control_bytes = len(handshake) if round_index == 1 else 0
        if round_index == 1 and handshake:
            message_details.append(_detail("handshake", "session capability/schema/template handshake", len(handshake), reference_type="session", registration_required=True))
        data_bytes = 0
        header_bytes = 0
        state_full_bytes = 0
        state_delta_bytes = 0
        unknown_before = 0
        fallback_before = 0
        memory_injected_this_round = False
        if group == "C1":
            text_messages = _text_messages(semantic)
            data_bytes = sum(len(message.encode("utf-8")) for message in text_messages)
            message_details.extend(
                _detail("text_message", f"text hop {index}", len(message.encode("utf-8")), receiver=FLOW[index])
                for index, message in enumerate(text_messages, 1)
            )
            resolved = semantic
            prompt = compile_executor_prompt(resolved)
            prompt_audit = prompt_semantic_coverage(resolved, prompt)
        elif group == "C2":
            assert v2 is not None and v2_capability is not None
            registration = v2.encode_task_registration(semantic["task"])
            task_ref = v2.references.register("task", semantic["task"])
            actions = [
                v2.encode_action(
                    action="execute", sender=FLOW[index], receiver=FLOW[index + 1],
                    capability_id=v2_capability, task_ref=task_ref,
                    inputs={"state": state, "memory": memory},
                )
                for index in range(3)
            ]
            wire = [registration, *actions]
            control_bytes += len(registration)
            data_bytes = sum(len(payload) for payload in actions)
            header_bytes = sum(len(b'{"t":"action","v":"compact_protocol_v2"}') for _ in actions)
            message_details.append(_detail("task_registration", "v2 task registration json", len(registration), reference_type="task", registration_required=True))
            message_details.extend(
                _detail("action_frame", f"v2 action {index}", len(payload), receiver=FLOW[index], reference_type="action")
                for index, payload in enumerate(actions, 1)
            )
            resolved = semantic
            prompt = compile_executor_prompt(resolved)
            prompt_audit = prompt_semantic_coverage(resolved, prompt)
        else:
            assert v3 is not None
            unknown_before = v3.registry.unknown_reference_count
            fallback_before = v3.state.fallback_count
            transmissions = []
            for receiver in FLOW[1:]:
                routed_memory = memory if group == "C3" or receiver == "Executor" else []
                transmissions.append(
                    v3.transmit(
                        receiver=receiver.lower(), task=semantic["task"], state=state,
                        memory=routed_memory, novelty_gate=group == "C4",
                    )
                )
            for tx in transmissions:
                for item in tx.diagnostics:
                    category = item["message_type"]
                    if category == "registration":
                        category = f"{item['reference_type']}_registration" if item["reference_type"] != "memory" else "memory_reference"
                    message_details.append(_detail(
                        category,
                        f"{item['receiver']} {item['message_type']} {item['reference_type']}",
                        int(item["actual_wire_bytes"]),
                        sender=item["sender"],
                        receiver=item["receiver"],
                        reference_type=item["reference_type"],
                        reference_id=int(item["reference_id"]),
                        registration_required=bool(item["registration_required"]),
                        receiver_already_known=bool(item["receiver_already_known"]),
                        control_plane_bytes=int(item["control_plane_bytes"]),
                        data_plane_bytes=int(item["data_plane_bytes"]),
                        duplicate_registration_bytes=int(item["duplicate_registration_bytes"]),
                        sequence_registry_hit=bool(item["sequence_registry_hit"]),
                    ))
            control_bytes += sum(len(payload) for tx in transmissions for payload in tx.control)
            data_bytes = sum(
                len(tx.frame or b"") + len(tx.state_packet.payload if tx.state_packet else b"")
                for tx in transmissions
            )
            header_bytes = sum(_HEADER.size for tx in transmissions if tx.frame is not None)
            packets = [tx.state_packet for tx in transmissions if tx.state_packet is not None]
            state_full_bytes = sum(len(packet.payload) for packet in packets if packet.is_full)
            state_delta_bytes = sum(len(packet.payload) for packet in packets if not packet.is_full)
            resolved_actions = [
                v3.resolve(tx, receiver=FLOW[index + 1].lower())
                for index, tx in enumerate(transmissions)
            ]
            resolved = resolved_actions[1]
            prompt_semantic = dict(resolved)
            if group == "C4":
                prompt, prompt_audit = compile_safe_executor_prompt(prompt_semantic)
                memory_injected_this_round = int(prompt_audit.get("memory_count", 0)) > 0
            else:
                prompt = compile_executor_prompt(prompt_semantic)
                prompt_audit = prompt_semantic_coverage(prompt_semantic, prompt)
                memory_injected_this_round = bool(resolved["memory"])
        response = backend.generate(
            LLMRequest(
                (LLMMessage("system", "You are a Python benchmark solver. Return code only."), LLMMessage("user", prompt)),
                backend.model,
                temperature=0,
                max_tokens=max_tokens,
                seed=seed,
            )
        )
        task_success: bool | str = UNAVAILABLE
        official_count: int | str = UNAVAILABLE
        official_pass_count: int | str = UNAVAILABLE
        official_pass_rate: float | str = UNAVAILABLE
        parse_status: str = UNAVAILABLE
        candidate_sha256: str = UNAVAILABLE
        if backend_name == "openai_compatible":
            from generation.candidate_parser import parse_candidate
            from sandbox.private_eval import evaluate_private

            artifact = parse_candidate(response.text, task.function_name)
            parse_status = artifact["parse_status"]
            candidate_sha256 = artifact.get("candidate_sha256", UNAVAILABLE)
            if artifact["parse_status"] == "success":
                evaluation = evaluate_private(private_tasks[task.task_id], artifact["candidate_code"])
                task_success = bool(evaluation["task_success"])
                official_count = evaluation["official_test_count"]
                official_pass_count = evaluation["official_test_pass_count"]
                official_pass_rate = evaluation["official_test_pass_rate"]
            else:
                task_success = False
                official_count = 0
                official_pass_count = 0
                official_pass_rate = 0.0
        text_characters = sum(len(message) for message in text_messages)
        memory_json = canonical(resolved.get("memory", [])) if resolved.get("memory") else ""
        provider_real = response.usage.usage_available and response.usage.usage_source != "mock"
        record = {
            "schema_version": "1.0", "experiment_id": experiment_id, "experiment_group": group,
            "dataset": task.dataset, "seed": seed, "round_index": round_index,
            "group_id": task.group_id, "task_id": task.task_id,
            "inter_agent_text_characters": text_characters,
            "inter_agent_text_tokens": _sum_token([token_counter.count(value) for value in text_messages]),
            "llm_visible_context_tokens": token_counter.count(prompt),
            "prompt_sha256": __import__("hashlib").sha256(prompt.encode("utf-8")).hexdigest(),
            "provider_prompt_tokens": response.usage.prompt_tokens if provider_real else UNAVAILABLE,
            "provider_completion_tokens": response.usage.completion_tokens if provider_real else UNAVAILABLE,
            "provider_total_tokens": response.usage.total_tokens if provider_real else UNAVAILABLE,
            "binary_wire_bytes": data_bytes + control_bytes,
            "control_plane_bytes": control_bytes,
            "data_plane_bytes": data_bytes,
            "protocol_header_bytes": header_bytes,
            "handshake_count": int(round_index == 1 and bool(handshake)),
            "handshake_bytes": len(handshake) if round_index == 1 else 0,
            "reference_registration_bytes": control_bytes - (len(handshake) if round_index == 1 else 0),
            "registration_bytes": control_bytes - (len(handshake) if round_index == 1 else 0),
            "task_registration_bytes": sum(int(item.get("bytes", 0)) for item in message_details if item.get("category") == "task_registration"),
            "memory_registration_bytes": sum(int(item.get("bytes", 0)) for item in message_details if item.get("category") == "memory_reference"),
            "capability_registration_bytes": sum(int(item.get("bytes", 0)) for item in message_details if item.get("category") == "capability_registration"),
            "action_frame_bytes": sum(int(item.get("bytes", 0)) for item in message_details if item.get("category") == "action_frame"),
            "memory_reference_bytes": sum(int(item.get("bytes", 0)) for item in message_details if item.get("category") == "memory_reference"),
            "duplicate_registration_count": sum(1 for item in message_details if int(item.get("duplicate_registration_bytes", 0) or 0)),
            "duplicate_registration_bytes": sum(int(item.get("duplicate_registration_bytes", 0) or 0) for item in message_details),
            "sequence_shared_registry_hits": sum(1 for item in message_details if item.get("sequence_registry_hit")),
            "break_even_round": UNAVAILABLE,
            "repeated_context_bytes": v3.repeated_context_bytes if v3 else max(0, data_bytes - len(canonical(semantic).encode("utf-8"))),
            "deduplicated_context_bytes": v3.deduplicated_context_bytes if v3 else 0,
            "state_full_bytes": state_full_bytes,
            "state_delta_bytes": state_delta_bytes,
            "memory_injected_bytes": int(prompt_audit.get("memory_injected_bytes", len(memory_json.encode("utf-8")) if memory_injected_this_round else 0)),
            "provider_latency_seconds": response.latency_seconds if provider_real else UNAVAILABLE,
            "total_wall_time": time.perf_counter() - started,
            "request_count": 1,
            "task_success": task_success,
            "official_test_count": official_count,
            "official_test_pass_count": official_pass_count,
            "official_test_pass_rate": official_pass_rate,
            "parse_status": parse_status,
            "candidate_sha256": candidate_sha256,
            "semantic_hash_match": semantic_hash(resolved) == expected_hash,
            "unknown_reference_count": (v3.registry.unknown_reference_count - unknown_before) if v3 else 0,
            "fallback_count": (v3.state.fallback_count - fallback_before) if v3 else 0,
            "tokenizer_source": token_counter.source,
            "backend": backend_name,
            "infrastructure_failure": False,
            "model_quality_failure": bool(task_success is False),
            "public_leakage_count": 0,
            "prompt_semantic_coverage": prompt_audit.get("prompt_semantic_coverage_rate", UNAVAILABLE),
            "m10_stage_a_semantics": "same_canonical_semantics",
            "m10_stage_b_prompt_policy": "text_or_protocol_prompt_compiler",
            **prompt_audit,
            "message_byte_breakdown": message_details,
        }
        records.append(record)
    backend.close()
    return records


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _environment(model: str, tokenizer: LlamaTokenCounter) -> dict[str, Any]:
    return {
        "backend": os.getenv("LLM_BACKEND", "mock"),
        "base_url_configured": bool(os.getenv("LLM_BASE_URL")),
        "model": model,
        "tokenizer_source": tokenizer.source,
        "python": sys.version.split()[0],
        "platform": sys.platform,
    }


def _private_leakage_count(row: dict[str, Any]) -> int:
    forbidden = {"hidden_reference_tests", "candidate_code", "raw_response", "canonical_solution", "private_traceback", "api_key", "authorization"}
    text = json.dumps(row, ensure_ascii=False).lower()
    return sum(1 for key in forbidden if key in row or key in text)


def _normal_dataset(name: str) -> str:
    value = name.lower()
    if value in {"humanevalplus", "humaneval+", "humaneval_plus", "humaneval"}:
        return "humaneval"
    if value == "mbpp":
        return "mbpp"
    raise ValueError("unsupported dataset")


def _spec_datasets(spec: dict[str, Any], *, formal: bool) -> list[str]:
    names = spec.get("datasets") or [spec.get("dataset", "mbpp")]
    result = [_normal_dataset(str(name)) for name in names]
    return result


def preformal_preflight(root: Path, spec: dict[str, Any], output_dir: Path, *, backend_name: str, dry_run: bool, formal: bool = False) -> dict[str, Any]:
    tokenizer = LlamaTokenCounter()
    sequences = load_sequences(root)
    dataset_names = _spec_datasets(spec, formal=formal)
    selected = {name: sequences[name] for name in dataset_names}
    errors: list[str] = []
    if not formal and dataset_names != ["mbpp"]:
        errors.append("dataset_not_mbpp")
    if tuple(spec.get("groups", GROUPS)) != GROUPS:
        errors.append("groups_not_c1_c4")
    seeds = [int(seed) for seed in spec.get("seeds", [])]
    if seeds != [42, 43, 44]:
        errors.append("seeds_not_42_43_44")
    if any(len(tasks) != 10 for tasks in selected.values()):
        errors.append("dataset_task_count_not_10")
    planned = len(GROUPS) * len(seeds) * sum(len(tasks) for tasks in selected.values())
    expected = 240 if formal else 120
    if planned != int(spec.get("expected_record_count", spec.get("total_records", expected))):
        errors.append("planned_count_mismatch")
    if output_dir.exists() and any(output_dir.iterdir()) and not dry_run:
        errors.append("output_dir_not_empty")
    if backend_name == "openai_compatible" and tokenizer.source == UNAVAILABLE:
        errors.append("tokenizer_unavailable")
    if backend_name == "openai_compatible":
        base_url = os.getenv("LLM_BASE_URL", "").rstrip("/")
        try:
            with urlopen(base_url + "/models", timeout=15) as response:
                if response.status >= 400:
                    errors.append("llama_server_models_failed")
        except Exception:
            errors.append("llama_server_unreachable")
    try:
        from generation.candidate_parser import parse_candidate  # noqa: F401
        from sandbox.private_eval import evaluate_private  # noqa: F401
        for dataset, tasks in selected.items():
            private_tasks = _private_task_lookup(root, dataset)
            if tasks[0].task_id not in private_tasks:
                errors.append("private_evaluator_task_missing")
    except Exception:
        errors.append("parser_or_evaluator_unavailable")
    current_sha = _git("rev-parse", "HEAD")
    expected_sha = spec.get("freeze_git_sha")
    if expected_sha and expected_sha != "__FILL_AT_RUNTIME__" and expected_sha != current_sha:
        errors.append("freeze_sha_mismatch")
    result = {
        "valid": not errors,
        "errors": errors,
        "planned_records": planned,
        "seeds": seeds,
        "groups": list(GROUPS),
        "datasets": dataset_names,
        "rounds_per_group": 10,
        "current_git_sha": current_sha,
        "task_plan_hash": task_plan_hash_by_dataset(selected, seeds=seeds),
        "tokenizer_metadata_hash": tokenizer_metadata_hash(tokenizer),
        "tokenizer_source": tokenizer.source,
    }
    if errors:
        raise RuntimeError("M10 preformal preflight failed: " + ",".join(errors))
    return result


def run_preformal(root: Path, spec: dict[str, Any], output_dir: Path, *, backend_name: str, dry_run: bool, formal: bool = False) -> dict[str, Any]:
    preflight = preformal_preflight(root, spec, output_dir, backend_name=backend_name, dry_run=dry_run, formal=formal)
    if dry_run:
        print(json.dumps({"dry_run": True, **preflight}, ensure_ascii=False, sort_keys=True))
        return {"dry_run": True, **preflight}
    output_dir.mkdir(parents=True, exist_ok=False)
    tokenizer = LlamaTokenCounter()
    sequences = load_sequences(root)
    selected = {name: sequences[name] for name in preflight["datasets"]}
    seeds = [int(seed) for seed in spec["seeds"]]
    runtime_spec = dict(spec)
    runtime_spec["freeze_git_sha"] = preflight["current_git_sha"]
    runtime_spec["implementation_git_sha"] = preflight["current_git_sha"]
    runtime_spec["task_plan_hash"] = preflight["task_plan_hash"]
    runtime_spec["tokenizer_metadata_hash"] = preflight["tokenizer_metadata_hash"]
    records_path = output_dir / "records.jsonl"
    checkpoint_path = output_dir / "checkpoint.json"
    existing_keys: set[tuple[str, int, str, str]] = set()
    records: list[dict[str, Any]] = []
    for _dataset, tasks in selected.items():
        for seed in seeds:
            for group in GROUPS:
                for row in run_sequence(
                    tasks,
                    root=root,
                    group=group,
                    seed=seed,
                    experiment_id=spec["experiment_id"],
                    backend_name=backend_name,
                    max_tokens=spec["generation_parameters"]["max_tokens"],
                    token_counter=tokenizer,
                ):
                    key = (row["dataset"], int(row["seed"]), row["experiment_group"], row["task_id"])
                    if key in existing_keys:
                        raise RuntimeError("duplicate task key")
                    existing_keys.add(key)
                    row["freeze_git_sha"] = preflight["current_git_sha"]
                    row["implementation_git_sha"] = preflight["current_git_sha"]
                    row["task_plan_hash"] = preflight["task_plan_hash"]
                    row["result_scope"] = spec["result_scope"]
                    row["public_leakage_count"] = _private_leakage_count(row)
                    records.append(row)
                    with records_path.open("a", encoding="utf-8") as handle:
                        handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
                    _write_json(checkpoint_path, {"completed_records": len(records), "last_key": list(key), "freeze_git_sha": preflight["current_git_sha"]})
                    if (
                        row["semantic_hash_match"] is not True
                        or row["prompt_semantic_coverage_rate"] != 1.0
                        or row["required_task_fields_preserved"] is not True
                        or row["unknown_reference_count"] != 0
                        or row["public_leakage_count"] != 0
                        or row["infrastructure_failure"]
                        or row["provider_prompt_tokens"] == UNAVAILABLE
                    ):
                        raise RuntimeError("M10 preformal stop condition triggered")
    task_plan = [
        {"seed": seed, "group": group, "round_index": index + 1, "dataset": task.dataset, "task_id": task.task_id, "group_id": task.group_id}
        for _dataset, tasks in selected.items()
        for seed in seeds
        for group in GROUPS
        for index, task in enumerate(tasks)
    ]
    per_seed: dict[str, Any] = {}
    for seed in seeds:
        per_seed[str(seed)] = {}
        for group in GROUPS:
            rows = [row for row in records if int(row["seed"]) == seed and row["experiment_group"] == group]
            per_seed[str(seed)][group] = {
                "record_count": len(rows),
                "wire_bytes": sum(int(row["binary_wire_bytes"]) for row in rows),
                "provider_prompt_tokens": sum(int(row["provider_prompt_tokens"]) for row in rows),
                "task_success": sum(row["task_success"] is True for row in rows),
                "official_test_pass_count": sum(int(row["official_test_pass_count"]) for row in rows),
                "official_test_count": sum(int(row["official_test_count"]) for row in rows),
            }
    _write_json(output_dir / "spec.json", runtime_spec)
    _write_json(output_dir / "environment.json", _environment(os.getenv("LLM_MODEL", ""), tokenizer))
    _write_json(output_dir / "task_plan.json", {"task_plan_hash": preflight["task_plan_hash"], "records": task_plan})
    _write_json(output_dir / "per_seed_summary.json", per_seed)
    _write_json(output_dir / "completion_manifest.json", {"completed_records": len(records), "expected_records": preflight["planned_records"], "freeze_git_sha": preflight["current_git_sha"], "task_plan_hash": preflight["task_plan_hash"]})
    return {"record_count": len(records), "semantic_hash_match_rate": sum(row["semantic_hash_match"] for row in records) / len(records), "infrastructure_failure_count": sum(row["infrastructure_failure"] for row in records), "tokenizer_source": tokenizer.source}


def run_canary(root: Path, spec: dict[str, Any], output_dir: Path, *, backend_name: str, round_limit: int, dataset: str = "mbpp", seed: int = 42) -> dict[str, Any]:
    """Run a bounded M10 canary; full real-model execution requires explicit CLI flags."""
    if output_dir.exists():
        raise ValueError("M10 output directory already exists")
    output_dir.mkdir(parents=True)
    sequences = load_sequences(root)
    tokenizer = LlamaTokenCounter()
    records: list[dict[str, Any]] = []
    for group in GROUPS:
        records.extend(
            run_sequence(
                sequences[_normal_dataset(dataset)][:round_limit], root=root, group=group, seed=seed,
                experiment_id=spec["experiment_id"], backend_name=backend_name,
                max_tokens=spec["generation_parameters"]["max_tokens"], token_counter=tokenizer,
            )
        )
    path = output_dir / "records.jsonl"
    path.write_bytes(b"".join((json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8") for row in records))
    summary = {
        "result_scope": "m10_mock_canary" if backend_name == "mock" else "m10_real_backend_canary",
        "record_count": len(records), "round_limit": round_limit,
        "semantic_hash_match_rate": sum(row["semantic_hash_match"] for row in records) / len(records),
        "infrastructure_failure_count": sum(row["infrastructure_failure"] for row in records),
        "tokenizer_source": tokenizer.source,
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the independent M10 protocol-efficiency canary")
    parser.add_argument("--spec", default="experiments/m10_experiment_spec.json")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--backend", choices=("mock", "openai_compatible"), default="mock")
    parser.add_argument("--round-limit", type=int, default=2)
    parser.add_argument("--preformal", action="store_true")
    parser.add_argument("--formal", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--dataset", default="mbpp")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if not args.preformal and not 1 <= args.round_limit <= 10:
        parser.error("--round-limit must be between 1 and 10")
    root = ROOT
    spec = json.loads((root / args.spec).read_text(encoding="utf-8"))
    if args.preformal or args.formal:
        print(json.dumps(run_preformal(root, spec, Path(args.output_dir), backend_name=args.backend, dry_run=args.dry_run, formal=args.formal), ensure_ascii=False, sort_keys=True))
    else:
        print(json.dumps(run_canary(root, spec, Path(args.output_dir), backend_name=args.backend, round_limit=args.round_limit, dataset=args.dataset, seed=args.seed), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
