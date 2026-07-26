"""Run the frozen V8R3 formal experiment on Windows or openEuler."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import urllib.request
from dataclasses import asdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from memory.gated_shared_memory_v2 import GatedSharedMemoryV2
from protocol.transport.transport_evidence_security import scan_evidence
from runtime.v8r3_formal_runtime import V8R3Runtime


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def portable_input_sha(path: Path) -> str:
    """Hash UTF-8 experiment inputs independently of checkout line endings."""
    data = path.read_bytes()
    try:
        data = data.decode("utf-8").replace("\r\n", "\n").encode("utf-8")
    except UnicodeDecodeError:
        pass
    return sha(data)


def write(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def preflight_model() -> dict[str, Any]:
    base = __import__("os").environ.get("M11_V8R2_LLM_BASE_URL", "http://127.0.0.1:8000/v1").rstrip("/")
    try:
        with urllib.request.urlopen(base + "/models", timeout=10) as response:
            models = {str(item.get("id", "")) for item in json.loads(response.read().decode("utf-8")).get("data", [])}
    except Exception as exc:
        raise RuntimeError(f"provider preflight failed: {type(exc).__name__}") from exc
    if "local-llama31-8b-instruct" not in models:
        raise RuntimeError("frozen model unavailable")
    return {"status": "passed", "model": "local-llama31-8b-instruct", "provider_topology": "windows_hosted_provider_remote_client"}


def resolved_freeze(freeze: dict[str, Any]) -> dict[str, Any]:
    paths = ("experiments/m11/m11_v8r3_freeze.json", "experiments/m11/m11_v8r2_public_formal_tasks.json", "experiments/m11/m11_v8r2_memory_policy.json", "runtime/v8r3_formal_runtime.py", "state/vector_v2.py", "memory/gated_shared_memory_v2.py", "protocol/codec/canonical_cbor.py")
    return {**freeze, "input_manifest": [{"path": path, "sha256": portable_input_sha(ROOT / path)} for path in paths]}


def fixture_tasks(freeze: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    fixture = load(ROOT / freeze["public_fixture_path"])["tasks"]
    by_id = {item["task_id"]: item for item in fixture}
    families: dict[str, list[dict[str, Any]]] = {}
    for family, ids in freeze["families"].items():
        if len(ids) != 5 or any(item not in by_id for item in ids):
            raise RuntimeError("invalid frozen family fixture")
        families[family] = [by_id[item] for item in ids]
    return families


def aggregate(group: str, results: list[dict[str, Any]], receipts: list[dict[str, Any]], state: list[dict[str, Any]], memory: dict[str, Any]) -> dict[str, Any]:
    traces = [trace for result in results for trace in result["provider_traces"]]
    logical = [message for result in results for message in result["logical_messages"]]
    failed = sum(not result["first_passed"] for result in results)
    repaired = sum(bool(result["repair_succeeded"]) for result in results)
    return {
        "group": group, "task_count": len(results), "first_pass_success_rate": sum(bool(result["first_passed"]) for result in results) / len(results), "final_task_success_rate": sum(bool(result["final_passed"]) for result in results) / len(results),
        "initially_failed_count": failed, "repaired_count": repaired, "repair_success_rate": repaired / failed if failed else None, "mean_solver_attempts": sum(result["solver_attempts"] for result in results) / len(results), "provider_input_tokens": sum(int(trace["provider_prompt_tokens"]) for trace in traces if isinstance(trace.get("provider_prompt_tokens"), int)), "provider_output_tokens": sum(int(trace["provider_completion_tokens"]) for trace in traces if isinstance(trace.get("provider_completion_tokens"), int)),
        "message_count": len(logical), "text_characters": sum(len(json.dumps(message, ensure_ascii=False, sort_keys=True)) for message in logical) if group == "T" else 0, "actual_bytes_written": sum(int(receipt.get("actual_bytes_written", 0)) for receipt in receipts if receipt.get("receipt_direction") == "send"), "receiver_accounted_total": sum(int(receipt.get("actual_bytes_read", 0)) for receipt in receipts if receipt.get("receipt_direction") == "receive"), "wall_clock_latency": sum(float(result["elapsed_seconds"]) for result in results), "state_vector_bytes": sum(int(event.get("bytes", 0)) for event in state if event["event"] == "created"), "state_solver_use_count": sum(event["event"] == "state_used_in_solver" for event in state), "memory_metrics": memory.get("metrics", {"memory_injected_count": 0, "memory_reuse_count": 0}),
    }


def transport_accounting(receipts: list[dict[str, Any]]) -> dict[str, Any]:
    """Reconcile read/write evidence without charging a frame twice."""
    sent = [row for row in receipts if row.get("receipt_direction") == "send"]
    received = [row for row in receipts if row.get("receipt_direction") == "receive"]
    sender_total = sum(int(row.get("actual_bytes_written", 0)) for row in sent)
    receiver_total = sum(int(row.get("actual_bytes_read", 0)) for row in received)
    by_type: dict[str, dict[str, int]] = {}
    for row in sent:
        item = by_type.setdefault(str(row.get("message_type")), {"write_bytes": 0, "write_count": 0, "read_bytes": 0, "read_count": 0})
        item["write_bytes"] += int(row.get("actual_bytes_written", 0)); item["write_count"] += 1
    for row in received:
        item = by_type.setdefault(str(row.get("message_type")), {"write_bytes": 0, "write_count": 0, "read_bytes": 0, "read_count": 0})
        item["read_bytes"] += int(row.get("actual_bytes_read", 0)); item["read_count"] += 1
    return {
        "schema": "m11.v8r3.transport_accounting.v1", "sender_total": sender_total,
        "receiver_accounted_total": receiver_total, "sender_receiver_equal": sender_total == receiver_total,
        "charged_total": sender_total, "no_double_count": True,
        "unique_socket_write_count": len(sent), "receive_record_count": len(received),
        "by_message_type": by_type,
    }


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--output", type=Path); parser.add_argument("--platform-label", default=None); args = parser.parse_args()
    freeze = load(ROOT / "experiments/m11/m11_v8r3_freeze.json"); label = args.platform_label or platform.system().lower()
    out = args.output or ROOT / "runs/m11" / f"stage2_5_v8r3_{label}_formal_20260725"
    if out.exists(): raise RuntimeError("output already exists")
    tasks = fixture_tasks(freeze); out.mkdir(parents=True)
    write(out / "m11_v8r3_freeze_resolved.json", resolved_freeze(freeze)); write(out / "provider_preflight.json", preflight_model()); write(out / "public_task_fixture.json", {"families": tasks}); write(out / "memory_policy.json", load(ROOT / freeze["memory_policy_path"])); write(out / "platform_identity.json", {"platform_label": label, "system": platform.system(), "release": platform.release(), "machine": platform.machine(), "provider_topology": freeze["platform_provider_topology"]})
    summaries: list[dict[str, Any]] = []; group_messages: dict[str, list[dict[str, Any]]] = {}
    for group, config in freeze["groups"].items():
        runtime = V8R3Runtime(group=group, config=config, memory=None); runtime.start(); all_results: list[dict[str, Any]] = []; all_state: list[dict[str, Any]] = []; all_audit: list[dict[str, Any]] = []; memory_traces: dict[str, Any] = {}
        try:
            for family_id, family_tasks in tasks.items():
                runtime.memory = GatedSharedMemoryV2(dataset="mbpp_sanitized", task_group=family_id, seed=42, experiment_id=group, confidence_threshold=.65, relevance_threshold=.5, top_k=3, token_budget=128) if config["memory_enabled"] else None
                for index, task in enumerate(family_tasks):
                    result = asdict(runtime.run_task(task, family_id=family_id, family_index=index)); all_results.append(result); all_state.extend(result["state_lifecycle"]); all_audit.append(result["memory_audit"])
                if runtime.memory is not None: memory_traces[family_id] = runtime.memory.trace()
        finally:
            shutdown = runtime.shutdown()
        receipts = [{**item, "receipt_origin": "broker"} for item in shutdown["broker_transport_receipts"]] + [{**item, "receipt_origin": "worker"} for item in shutdown["worker_receipts"]]
        memory_out = {"families": memory_traces, "metrics": {key: sum(int(trace["metrics"].get(key, 0)) for trace in memory_traces.values()) for key in ("memory_query_count", "memory_hit_count", "memory_accept_count", "memory_reuse_count", "memory_injected_count", "memory_effective_reuse_count")}}
        write(out / f"{group}_task_results.json", all_results); write(out / f"{group}_provider_traces.json", [trace for result in all_results for trace in result["provider_traces"]]); write(out / f"{group}_logical_messages.json", [message for result in all_results for message in result["logical_messages"]]); write(out / f"{group}_state_lifecycle.json", all_state); write(out / f"{group}_memory_audit.json", all_audit); write(out / f"{group}_memory.json", memory_out); write(out / f"{group}_transport_receipts.json", receipts); write(out / f"{group}_transport_accounting.json", transport_accounting(receipts))
        summary = aggregate(group, all_results, receipts, all_state, memory_out); summaries.append(summary); write(out / f"{group}_summary.json", summary); group_messages[group] = [message for result in all_results for message in result["logical_messages"]]
    parity = [message["semantic_input_sha256"] for message in group_messages["T"]] == [message["semantic_input_sha256"] for message in group_messages["P"]]
    with (out / "group_summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[key for key in summaries[0] if key != "memory_metrics"]); writer.writeheader(); writer.writerows([{key: value for key, value in summary.items() if key != "memory_metrics"} for summary in summaries])
    report = {"schema": "m11.v8r3.formal_report.v1", "platform": label, "groups": summaries, "text_protocol_semantic_inputs_equal": parity, "state_solver_used": next(item for item in summaries if item["group"] == "PS")["state_solver_use_count"] > 0 and next(item for item in summaries if item["group"] == "PSM")["state_solver_use_count"] > 0, "memory_injected": next(item for item in summaries if item["group"] == "PSM")["memory_metrics"]["memory_injected_count"] > 0, "memory_reused": next(item for item in summaries if item["group"] == "PSM")["memory_metrics"]["memory_reuse_count"] > 0, "openeuler_gate_started": False, "stage3_started": False, "freeze_created": False, "real_canary_started": False, "ten_task_experiment_started": False, "push_merge_tag_status": "none"}
    write(out / "PUBLIC_REPORT.json", report)
    security = scan_evidence([path for path in out.iterdir() if path.suffix == ".json" and path.name != "security_audit.json"]); write(out / "security_audit.json", security)
    report["security_valid"] = security["valid"]; write(out / "PUBLIC_REPORT.json", report)
    files = [path for path in out.iterdir() if path.is_file() and path.name not in {"artifact_manifest.json", "independent_verifier.json"}]
    write(out / "artifact_manifest.json", {"schema": "m11.v8r3.manifest.v1", "files": [{"name": path.name, "size": path.stat().st_size, "sha256": sha(path.read_bytes())} for path in sorted(files)]})
    print(json.dumps(report, ensure_ascii=False, sort_keys=True)); return 0


if __name__ == "__main__": raise SystemExit(main())
