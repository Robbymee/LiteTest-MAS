"""Independent, raw-artifact verifier for a V8R2 Windows formal run."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from protocol.transport.transport_evidence_security import scan_evidence

GROUPS = ("Full", "NoCritic", "NoRetriever", "NoMemory")
ORDER = ["mbpp_sanitized:" + str(item) for item in (118, 16, 285, 565, 7, 101, 119, 223, 597, 733, 605, 256, 14, 163, 458)]


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(condition: bool, label: str, errors: list[str]) -> bool:
    if not condition:
        errors.append(label)
    return condition


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    args = parser.parse_args(); out = args.run
    errors: list[str] = []
    freeze = load(out / "m11_v8r2_windows_formal_freeze.json")
    check(freeze.get("task_order") == ORDER, "frozen_task_order", errors)
    check(freeze.get("max_solver_attempts") == 2 and freeze.get("ablation_transport") == "canonical_cbor", "frozen_runtime_parameters", errors)
    for item in freeze.get("inputs", []):
        path = ROOT / item["relative_path"]
        check(path.is_file() and digest(path) == item["sha256"], f"frozen_input:{item['relative_path']}", errors)
    all_group_results: dict[str, list[dict[str, Any]]] = {}
    full_traces: list[dict[str, Any]] = []
    for group in GROUPS:
        results = load(out / f"{group}_task_results.json"); all_group_results[group] = results
        check([item.get("task_id") for item in results] == ORDER, f"{group}:task_order", errors)
        retrieval = load(out / f"{group}_retrieval_audit.json")
        check(len(retrieval) == 15, f"{group}:retrieval_count", errors)
        for result in results:
            checks = result.get("executor_results", [])
            check(1 <= len(checks) <= 2 and result.get("solver_attempts") == len(checks), f"{group}:{result.get('task_id')}:solver_attempt_bound", errors)
            for observation in checks:
                check(set(("task_id", "test_id", "test_version", "test_source", "passed", "failure_code", "failure_summary", "candidate_sha256", "stdout_sha256", "stderr_sha256")) <= set(observation), f"{group}:{result.get('task_id')}:public_executor_schema", errors)
                check(observation.get("test_source") == "public" and observation.get("test_version") == "m11.v8r2.public_executor.v1", f"{group}:{result.get('task_id')}:public_executor_identity", errors)
            roles = {trace.get("role") for trace in result.get("traces", [])}
            check({"Planner", "Solver", "Summarizer"} <= roles, f"{group}:{result.get('task_id')}:core_roles", errors)
            for trace in result.get("traces", []):
                check(all(trace.get(key) not in (None, "", "unavailable") for key in ("worker_id", "pid", "request_id", "prompt_hash", "output_hash", "state_update_hash")), f"{group}:{result.get('task_id')}:provider_trace", errors)
            if group == "NoCritic" and not result.get("first_passed"):
                check(result.get("solver_attempts") == 1 and "Critic" not in roles, f"{group}:{result.get('task_id')}:no_critic_invariant", errors)
            if group == "NoRetriever":
                check("Retriever" not in roles, f"{group}:{result.get('task_id')}:no_retriever_trace", errors)
        for index, audit in enumerate(retrieval):
            sources = audit.get("source_task_ids", [])
            allowed = set(ORDER[:index])
            check(set(sources) <= allowed and audit.get("self_excluded") and audit.get("future_task_blindness_valid"), f"{group}:{audit.get('task_id')}:memory_time_scope", errors)
            if group == "NoMemory":
                check(audit.get("retrieval_empty") and not audit.get("memory_enabled"), f"NoMemory:{audit.get('task_id')}:empty_memory", errors)
        memory = load(out / f"{group}_memory.json")
        if group == "NoMemory":
            check(memory.get("records") == [], "NoMemory:records_empty", errors)
        else:
            for record in memory.get("records", []):
                required = {"algorithm_family", "edge_case_tags", "applicability_conditions", "reusable_strategy", "source_task_id", "source_result", "summarizer_request_sha256", "summarizer_response_sha256", "sanitization_status", "memory_record_sha256"}
                check(required <= set(record), f"{group}:memory_schema", errors)
                check(record.get("source_result") == "success" and record.get("sanitization_status") == "accepted", f"{group}:memory_reusable_safety", errors)
        if group == "Full":
            full_traces = [trace for result in results for trace in result["traces"]]
    # The three requested roles must be true independent provider processes,
    # globally; Critic may only appear if a public first attempt naturally fails.
    global_roles = {trace["role"] for trace in full_traces}
    check({"Planner", "Solver"} <= global_roles, "full_real_planner_solver", errors)
    natural_repair = any(item["repair_attempted"] for item in all_group_results["Full"])
    if natural_repair:
        check("Critic" in global_roles, "natural_repair_critic", errors)
    text, protocol = load(out / "text_replay.json"), load(out / "protocol_replay.json")
    check(text.get("logical_payload_hashes") == protocol.get("logical_payload_hashes"), "replay_payload_parity", errors)
    for name, replay in (("text", text), ("protocol", protocol)):
        receipts = replay.get("receipts", [])
        check(replay.get("sender_receiver_equal") and replay.get("sender_total") == replay.get("receiver_accounted_total"), f"{name}:sender_receiver_reconciliation", errors)
        check(sum(int(item["actual_bytes_written"]) for item in receipts) == replay.get("actual_bytes_written"), f"{name}:unique_write_accounting", errors)
        check(replay.get("receipt_count") == len(receipts) and replay.get("message_count") * 2 == len(receipts), f"{name}:ack_receipt_count", errors)
    manifest = load(out / "artifact_manifest.json")
    for item in manifest.get("files", []):
        path = out / item["name"]
        check(path.is_file() and path.stat().st_size == item["size"] and digest(path) == item["sha256"], f"manifest:{item['name']}", errors)
    security = load(out / "security_audit.json")
    scan = scan_evidence([path for path in out.iterdir() if path.suffix == ".json" and path.name not in {"artifact_manifest.json", "security_audit.json", "independent_verifier.json"}])
    check(security.get("valid") and scan.get("valid"), "security_scan", errors)
    report = {
        "schema": "m11.v8r2.windows_formal_independent_verifier.v1",
        "valid": not errors,
        "errors": errors,
        "task_level_executor_valid": not any("public_executor" in item for item in errors),
        "natural_repair_triggered": natural_repair,
        "fault_injection_diagnostic_used": (out / "fault_injection_diagnostic.json").is_file(),
        "payload_hashes_equal": text.get("logical_payload_hashes") == protocol.get("logical_payload_hashes"),
        "protocol_accounting_verified": not any("reconciliation" in item or "unique_write" in item for item in errors),
        "memory_policy_valid": not any("memory_schema" in item or "memory_reusable" in item for item in errors),
        "future_task_blindness_valid": not any("memory_time_scope" in item for item in errors),
        "evidence_manifest_valid": not any(item.startswith("manifest:") for item in errors),
        "security_valid": not any(item == "security_scan" for item in errors),
        "windows_v8r2_evidence_complete": not errors,
        "openeuler_gate_started": False, "stage3_started": False, "freeze_created": False, "real_canary_started": False, "ten_task_experiment_started": False, "push_merge_tag_status": "none",
    }
    (out / "independent_verifier.json").write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
