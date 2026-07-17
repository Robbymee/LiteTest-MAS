"""Independent M10 CompactProtocol V3 mock and real-backend canary runner."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from llm.config import LLMConfig, create_backend
from llm.models import LLMMessage, LLMRequest
from protocol.binary_frame import _HEADER
from protocol.compact_v2 import CompactProtocolV2
from protocol.compact_v3 import CompactProtocolV3
from protocol.session_registry import canonical, public_value
from runtime.prompt_compiler import compile_executor_prompt, semantic_hash


GROUPS = ("C1", "C2", "C3", "C4")
UNAVAILABLE = "unavailable"
FLOW = ("Planner", "Retriever", "Executor", "Summarizer")


@dataclass(frozen=True)
class PublicTask:
    dataset: str
    group_id: str
    task_id: str
    function_name: str

    def semantic(self, state: dict[str, Any], memory: list[dict[str, Any]]) -> dict[str, Any]:
        """Return the canonical public object shared by all experiment groups."""
        value = {
            "task": {
                "task_id": self.task_id,
                "function_name": self.function_name,
                "description": "Implement the public function " + self.function_name + ".",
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
        tasks: list[PublicTask] = []
        for group in manifest["groups"]:
            functions = group["expected_function_names"]
            tasks.extend(
                PublicTask(dataset, group["group_id"], task_id, functions[index])
                for index, task_id in enumerate(group["task_ids"])
            )
        if len(tasks) != 10:
            raise ValueError("M10 requires ten public tasks per dataset sequence")
        result[dataset] = tasks
    return result


def _sum_token(values: list[int | str]) -> int | str:
    return sum(values) if all(isinstance(value, int) for value in values) else UNAVAILABLE


def _text_messages(semantic: dict[str, Any]) -> list[str]:
    compact = canonical(semantic)
    return [
        "Planner to Retriever: " + compact,
        "Retriever to Executor: " + compact,
        "Executor to Summarizer: " + compact,
    ]


def run_sequence(
    tasks: list[PublicTask],
    *,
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
    c4_memory_injected = False
    for round_index, task in enumerate(tasks, 1):
        state = {"phase": "generation", "progress_code": round_index, "retry_count": 0, "error_code": "none"}
        semantic = task.semantic(state, memory)
        expected_hash = semantic_hash(semantic)
        text_messages: list[str] = []
        control_bytes = len(handshake) if round_index == 1 else 0
        data_bytes = 0
        header_bytes = 0
        state_full_bytes = 0
        state_delta_bytes = 0
        unknown_before = 0
        fallback_before = 0
        if group == "C1":
            text_messages = _text_messages(semantic)
            data_bytes = sum(len(message.encode("utf-8")) for message in text_messages)
            resolved = semantic
            prompt = compile_executor_prompt(resolved)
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
            resolved = semantic
            prompt = "Use these V2 JSON messages.\n" + "\n".join(payload.decode("utf-8") for payload in wire)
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
            if group == "C4" and c4_memory_injected:
                prompt_semantic["memory"] = []
            prompt = compile_executor_prompt(prompt_semantic)
            if group == "C4" and resolved["memory"]:
                c4_memory_injected = True
        response = backend.generate(
            LLMRequest(
                (LLMMessage("system", "Return a concise public answer."), LLMMessage("user", prompt)),
                backend.model,
                temperature=0,
                max_tokens=max_tokens,
                seed=seed,
            )
        )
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
            "provider_prompt_tokens": response.usage.prompt_tokens if provider_real else UNAVAILABLE,
            "provider_completion_tokens": response.usage.completion_tokens if provider_real else UNAVAILABLE,
            "binary_wire_bytes": data_bytes + control_bytes,
            "control_plane_bytes": control_bytes,
            "data_plane_bytes": data_bytes,
            "protocol_header_bytes": header_bytes,
            "handshake_count": int(round_index == 1 and bool(handshake)),
            "handshake_bytes": len(handshake) if round_index == 1 else 0,
            "reference_registration_bytes": control_bytes - (len(handshake) if round_index == 1 else 0),
            "repeated_context_bytes": v3.repeated_context_bytes if v3 else max(0, data_bytes - len(canonical(semantic).encode("utf-8"))),
            "deduplicated_context_bytes": v3.deduplicated_context_bytes if v3 else 0,
            "state_full_bytes": state_full_bytes,
            "state_delta_bytes": state_delta_bytes,
            "memory_injected_bytes": len(memory_json.encode("utf-8")) if not (group == "C4" and c4_memory_injected and round_index > 1) else 0,
            "provider_latency_seconds": response.latency_seconds if provider_real else UNAVAILABLE,
            "total_wall_time": time.perf_counter() - started,
            "task_success": UNAVAILABLE,
            "semantic_hash_match": semantic_hash(resolved) == expected_hash,
            "unknown_reference_count": (v3.registry.unknown_reference_count - unknown_before) if v3 else 0,
            "fallback_count": (v3.state.fallback_count - fallback_before) if v3 else 0,
            "tokenizer_source": token_counter.source,
            "backend": backend_name,
            "infrastructure_failure": False,
        }
        records.append(record)
    backend.close()
    return records


def run_canary(root: Path, spec: dict[str, Any], output_dir: Path, *, backend_name: str, round_limit: int) -> dict[str, Any]:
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
                sequences["mbpp"][:round_limit], group=group, seed=42,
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
    args = parser.parse_args()
    if not 1 <= args.round_limit <= 10:
        parser.error("--round-limit must be between 1 and 10")
    root = ROOT
    spec = json.loads((root / args.spec).read_text(encoding="utf-8"))
    print(json.dumps(run_canary(root, spec, Path(args.output_dir), backend_name=args.backend, round_limit=args.round_limit), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
