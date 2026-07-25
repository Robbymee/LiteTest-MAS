"""Raw-artifact verifier for V8R3 Windows/openEuler evidence."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
import sys
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from protocol.transport.transport_evidence_security import scan_evidence
from scripts.run_m11_v8r3_formal import portable_input_sha

GROUPS = ("T", "P", "PS", "PSM")


def load(path: Path) -> Any: return json.loads(path.read_text(encoding="utf-8"))
def digest(path: Path) -> str: return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("run", type=Path); args = parser.parse_args(); out = args.run; errors: list[str] = []
    freeze = load(out / "m11_v8r3_freeze_resolved.json"); expected_ids = [task for family in freeze["families"].values() for task in family]
    for item in freeze["input_manifest"]:
        path = ROOT / item["path"]
        if not path.is_file() or portable_input_sha(path) != item["sha256"]: errors.append("freeze_input:" + item["path"])
    semantic: dict[str, list[str]] = {}
    for group in GROUPS:
        results = load(out / f"{group}_task_results.json")
        if [result.get("task_id") for result in results] != expected_ids: errors.append(group + ":task_order")
        for result in results:
            if not 1 <= int(result["solver_attempts"]) <= 2: errors.append(group + ":attempt_bound")
            for observation in result["executor_results"]:
                if observation.get("test_source") != "public" or observation.get("test_version") != freeze["public_test_version"]: errors.append(group + ":public_executor")
            roles = {trace.get("role") for trace in result["provider_traces"]}
            if not {"Planner", "Retriever", "Solver", "Summarizer"} <= roles: errors.append(group + ":roles")
            if result["repair_attempted"] and "Critic" not in roles: errors.append(group + ":critic_causality")
        messages = load(out / f"{group}_logical_messages.json"); semantic[group] = [message["semantic_input_sha256"] for message in messages]
        receipts = load(out / f"{group}_transport_receipts.json")
        sends = [row for row in receipts if row.get("receipt_direction") == "send"]
        reads = [row for row in receipts if row.get("receipt_direction") == "receive"]
        if not sends or not reads or any(int(receipt.get("actual_bytes_written", 0)) <= 0 for receipt in sends): errors.append(group + ":receipt_write")
        if any(int(receipt.get("actual_bytes_read", 0)) <= 0 for receipt in reads): errors.append(group + ":receipt_read")
        accounting = load(out / f"{group}_transport_accounting.json")
        sender_total = sum(int(row.get("actual_bytes_written", 0)) for row in sends)
        receiver_total = sum(int(row.get("actual_bytes_read", 0)) for row in reads)
        if sender_total != receiver_total or not accounting.get("sender_receiver_equal") or int(accounting.get("charged_total", -1)) != sender_total or not accounting.get("no_double_count"): errors.append(group + ":receipt_reconciliation")
        lifecycle = load(out / f"{group}_state_lifecycle.json")
        if group in {"PS", "PSM"}:
            needed = {"created", "registered", "sent", "received", "resolved", "validated", "state_used_in_retrieval", "state_used_in_solver"}
            if not needed <= {event["event"] for event in lifecycle}: errors.append(group + ":state_lifecycle")
            if any(event.get("bytes") not in (None, 33) for event in lifecycle): errors.append(group + ":state_bytes")
        elif lifecycle: errors.append(group + ":unexpected_state")
        memory = load(out / f"{group}_memory.json")
        metrics = memory.get("metrics", {})
        if group == "PSM":
            if not int(metrics.get("memory_injected_count", 0)) > 0: errors.append("PSM:memory_injection")
            if not int(metrics.get("memory_reuse_count", 0)) > 0: errors.append("PSM:memory_reuse")
            audit = load(out / "PSM_memory_audit.json")
            order = {task_id: index for index, task_id in enumerate(expected_ids)}
            for row in audit:
                if any(order.get(source, 10**6) >= order[row["task_id"]] for source in row["retrieved_source_task_ids"]): errors.append("PSM:future_or_self_memory")
        elif int(metrics.get("memory_injected_count", 0)) or int(metrics.get("memory_reuse_count", 0)): errors.append(group + ":unexpected_memory")
    if semantic["T"] != semantic["P"]: errors.append("text_protocol_semantic_parity")
    manifest = load(out / "artifact_manifest.json")
    for item in manifest["files"]:
        path = out / item["name"]
        if not path.is_file() or path.stat().st_size != item["size"] or digest(path) != item["sha256"]: errors.append("manifest:" + item["name"])
    security = scan_evidence([path for path in out.iterdir() if path.suffix == ".json" and path.name not in {"artifact_manifest.json", "security_audit.json", "independent_verifier.json"}])
    if not security["valid"] or not load(out / "security_audit.json")["valid"]: errors.append("security")
    report = {"schema": "m11.v8r3.independent_verifier.v1", "valid": not errors, "errors": sorted(set(errors)), "text_protocol_semantic_inputs_equal": semantic["T"] == semantic["P"], "statevector_verified": not any("state" in error for error in errors), "memory_reuse_verified": not any("memory" in error for error in errors), "manifest_valid": not any(error.startswith("manifest:") for error in errors), "security_valid": "security" not in errors, "openeuler_v8r3_gate_passed": False, "eligible_for_stage3_review": False}
    write = out / "independent_verifier.json"; write.write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, sort_keys=True)); return 0 if report["valid"] else 1


if __name__ == "__main__": raise SystemExit(main())
