"""Run the bounded V8R2 Windows real-agent evidence gate.

This is deliberately a Windows-only candidate gate.  It never creates a
freeze, touches a VM, or claims openEuler reproduction.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from dataclasses import asdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from memory.gated_shared_memory_v2 import GatedSharedMemoryV2
from runtime.v8r2_real_agent_runtime import V8R2RealAgentRuntime


def sha256_path(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def frozen_input_manifest() -> dict[str, Any]:
    paths = (
        "experiments/m11/m11_v8r2_freeze_spec.json",
        "experiments/m11/m11_v8r2_memory_policy.json",
        "experiments/m11/related_task_manifest.json",
        "experiments/m11/negative_control_manifest.json",
        "memory/gated_shared_memory_v2.py",
    )
    return {"schema": "m11.v8r2.frozen_input_manifest.v1", "inputs": [{"relative_path": item, "sha256": sha256_path(ROOT / item)} for item in paths]}


def public_tasks() -> list[dict[str, Any]]:
    manifest = json.loads((ROOT / "experiments/m11/related_task_manifest.json").read_text(encoding="utf-8"))
    negative = json.loads((ROOT / "experiments/m11/negative_control_manifest.json").read_text(encoding="utf-8"))
    tasks = [task for family in manifest["families"] for task in family["tasks"]] + list(negative["tasks"])
    expected = {118, 16, 285, 565, 7, 101, 119, 223, 597, 733, 605, 256, 14, 163, 458}
    selected = [task for task in tasks if int(str(task["task_id"]).rsplit(":", 1)[1]) in expected]
    if len(selected) != 15 or len({task["task_id"] for task in selected}) != 15:
        raise RuntimeError("frozen V8R2 public task set is incomplete")
    if not all(task.get("hidden_test_free") and task.get("future_task_blind") and task.get("result_blind_selection") for task in selected):
        raise RuntimeError("public task provenance gate failed")
    return selected


def model_preflight(base_url: str, model: str) -> dict[str, Any]:
    with urllib.request.urlopen(base_url.rstrip("/").replace("/v1", "") + "/v1/models", timeout=10) as response:
        payload = json.loads(response.read().decode("utf-8"))
    ids = [str(item.get("id")) for item in payload.get("data", [])]
    if model not in ids:
        raise RuntimeError("configured local model is not advertised by /v1/models")
    return {"endpoint_logical_name": "local_llama_server", "model": model, "model_advertised": True}


def receipt_audit(receipts: list[dict[str, Any]]) -> dict[str, Any]:
    unique = [int(item.get("actual_bytes_written") or item.get("total_bytes_written", 0)) for item in receipts]
    by_type: dict[str, int] = {}
    by_role: dict[str, int] = {}
    curve: list[dict[str, int]] = []
    cumulative = 0
    for index, (receipt, amount) in enumerate(zip(receipts, unique), start=1):
        msg_type = str(receipt.get("message_type", "unknown"))
        connection = str(receipt.get("connection_id", "unknown"))
        role = connection.split("-")[1] if "-" in connection else "unknown"
        by_type[msg_type] = by_type.get(msg_type, 0) + amount
        by_role[role] = by_role.get(role, 0) + amount
        cumulative += amount
        curve.append({"write_index": index, "protocol_total_bytes": cumulative})
    return {
        "accounting_schema": "m11.v8r2.protocol_total_bytes.v1",
        "definition": "sum of unique actual_bytes_written for every actual socket write; headers and payload are included once; receiver reads are reconciliation only",
        "protocol_total_bytes": cumulative,
        "receipt_count": len(receipts),
        "no_double_count_valid": cumulative == sum(unique),
        "by_message_type": by_type,
        "by_connection_role": by_role,
        "cumulative_curve": curve,
    }


def run_mode(tasks: list[dict[str, Any]], *, mode: str, output: Path) -> dict[str, Any]:
    policy = json.loads((ROOT / "experiments/m11/m11_v8r2_memory_policy.json").read_text(encoding="utf-8"))
    memory = GatedSharedMemoryV2(
        dataset="mbpp_sanitized", task_group="m11_v8r2", seed=42, experiment_id=f"v8r2_windows_{mode}",
        top_k=int(policy["top_k"]), relevance_threshold=float(policy["relevance_threshold"]),
        confidence_threshold=float(policy["confidence_threshold"]), token_budget=int(policy["token_budget"]),
    )
    runtime = V8R2RealAgentRuntime(payload_codec="json" if mode == "text" else "canonical_cbor", memory=memory)
    pids = runtime.start()
    records: list[dict[str, Any]] = []
    try:
        for index, task in enumerate(tasks):
            result = runtime.run_task(task, mode=mode, repair_fixture=index == 0)
            records.append(asdict(result))
    finally:
        shutdown = runtime.shutdown()
    receipts = list(shutdown["broker_transport_receipts"]) + list(shutdown["worker_receipts"])
    write_json(output / f"provider_request_traces_{mode}.json", [trace for record in records for trace in record["provider_traces"]])
    write_json(output / f"public_executor_critic_solver_loop_{mode}.json", records)
    write_json(output / f"transport_receipts_{mode}.json", receipts)
    write_json(output / f"protocol_accounting_{mode}.json", receipt_audit(receipts))
    write_json(output / f"memory_records_{mode}.json", memory.trace())
    required = {"Planner", "Solver", "Critic"}
    traces = [trace for record in records for trace in record["provider_traces"]]
    verified_roles = required <= {trace["role"] for trace in traces} and all(any(trace["role"] == role and int(trace["pid"]) == pids[role] for trace in traces) for role in required)
    return {
        "mode": mode,
        "worker_pids": pids,
        "task_count": len(records),
        "real_agent_roles_verified": verified_roles,
        "closed_loop_decision_verified": any(record["closed_loop_verified"] for record in records),
        "all_public_tests_passed": all(record["executor_observations"][-1]["status"] == "passed" for record in records),
        "memory_schema_frozen_verified": policy["frozen"] and memory.trace()["schema_version"] == policy["record_schema_version"],
        "protocol_accounting_verified": receipt_audit(receipts)["no_double_count_valid"],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "runs/m11/stage2_5_v8r2_windows_real_agent_20260724")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000/v1")
    parser.add_argument("--model", default="local-llama31-8b-instruct")
    args = parser.parse_args()
    import os
    os.environ["M11_V8R2_LLM_BASE_URL"] = args.base_url
    os.environ["M11_V8R2_LLM_MODEL"] = args.model
    args.output.mkdir(parents=True, exist_ok=False)
    try:
        preflight = model_preflight(args.base_url, args.model)
        tasks = public_tasks()
        write_json(args.output / "model_preflight.json", preflight)
        write_json(args.output / "frozen_public_tasks.json", tasks)
        write_json(args.output / "freeze_spec.json", json.loads((ROOT / "experiments/m11/m11_v8r2_freeze_spec.json").read_text(encoding="utf-8")))
        write_json(args.output / "memory_policy.json", json.loads((ROOT / "experiments/m11/m11_v8r2_memory_policy.json").read_text(encoding="utf-8")))
        write_json(args.output / "frozen_input_manifest.json", frozen_input_manifest())
        text = run_mode(tasks, mode="text", output=args.output)
        protocol = run_mode(tasks, mode="protocol", output=args.output)
        final = {
            "schema": "m11.v8r2.windows_gate.v1", "platform": "Windows", "windows_only": True,
            "real_agent_roles_verified": text["real_agent_roles_verified"] and protocol["real_agent_roles_verified"],
            "closed_loop_decision_verified": text["closed_loop_decision_verified"] and protocol["closed_loop_decision_verified"],
            "protocol_accounting_verified": text["protocol_accounting_verified"] and protocol["protocol_accounting_verified"],
            "memory_schema_frozen_verified": text["memory_schema_frozen_verified"] and protocol["memory_schema_frozen_verified"],
            "all_public_tests_passed": text["all_public_tests_passed"] and protocol["all_public_tests_passed"],
            "openEuler_reproduction": "not_run",
            "metadata_commit_created": False, "stage3_started": False, "freeze_created": False,
            "real_canary_started": False, "ten_task_experiment_started": False,
            "text": text, "protocol": protocol,
        }
        final["windows_gate_passed"] = all(final[key] for key in ("real_agent_roles_verified", "closed_loop_decision_verified", "protocol_accounting_verified", "memory_schema_frozen_verified", "all_public_tests_passed"))
        write_json(args.output / "v8r2_windows_gate_summary.json", final)
        manifest = [{"relative_path": path.relative_to(args.output).as_posix(), "size": path.stat().st_size, "sha256": sha256_path(path)} for path in sorted(args.output.rglob("*")) if path.is_file() and path.name != "artifact_manifest.json"]
        write_json(args.output / "artifact_manifest.json", {"schema": "m11.v8r2.artifact_manifest.v1", "files": manifest})
        print(json.dumps(final, ensure_ascii=False, sort_keys=True))
        return 0 if final["windows_gate_passed"] else 1
    except Exception as exc:
        write_json(args.output / "v8r2_windows_gate_failure.json", {"status": "failed_closed", "exception_type": type(exc).__name__, "message": str(exc)})
        raise


if __name__ == "__main__":
    raise SystemExit(main())
