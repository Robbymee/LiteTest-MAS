"""Independently validate V8R2 Windows evidence from raw artifacts only."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from protocol.transport.transport_evidence_security import scan_evidence


REQUIRED = ("Planner", "Solver", "Critic")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_mode(root: Path, mode: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    traces = load(root / f"provider_request_traces_{mode}.json")
    loops = load(root / f"public_executor_critic_solver_loop_{mode}.json")
    receipts = load(root / f"transport_receipts_{mode}.json")
    accounting = load(root / f"protocol_accounting_{mode}.json")
    roles = {item.get("role") for item in traces}
    for role in REQUIRED:
        subset = [item for item in traces if item.get("role") == role]
        if not subset or any(not isinstance(item.get("pid"), int) or not item.get("request_id") for item in subset):
            errors.append(f"{mode}:missing_or_invalid_provider_trace:{role}")
    if not set(REQUIRED) <= roles:
        errors.append(f"{mode}:core_roles_missing")
    loop_ok = False
    for record in loops:
        obs = record.get("executor_observations", [])
        seq = [trace.get("role") for trace in record.get("provider_traces", [])]
        if len(obs) >= 2 and obs[0].get("status") == "failed" and obs[-1].get("status") == "passed" and seq.count("Solver") >= 2 and "Critic" in seq:
            critic_index = seq.index("Critic")
            second_solver_index = seq.index("Solver", seq.index("Solver") + 1)
            if critic_index < second_solver_index and record.get("first_candidate_hash") != record.get("final_candidate_hash"):
                loop_ok = True
                break
    if not loop_ok:
        errors.append(f"{mode}:closed_loop_not_reconstructed")
    actual = [int(item.get("actual_bytes_written") or item.get("total_bytes_written", 0)) for item in receipts]
    if sum(actual) != accounting.get("protocol_total_bytes") or not accounting.get("no_double_count_valid"):
        errors.append(f"{mode}:protocol_total_bytes_mismatch")
    if any(value < 0 for value in actual):
        errors.append(f"{mode}:negative_socket_write")
    return not errors, errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence-dir", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = args.evidence_dir
    errors: list[str] = []
    for name in ("freeze_spec.json", "memory_policy.json", "frozen_public_tasks.json", "frozen_input_manifest.json", "artifact_manifest.json"):
        if not (root / name).is_file():
            errors.append(f"missing:{name}")
    if not errors:
        policy, tasks, manifest = load(root / "memory_policy.json"), load(root / "frozen_public_tasks.json"), load(root / "artifact_manifest.json")
        input_manifest = load(root / "frozen_input_manifest.json")
        expected = {"mbpp_sanitized:118", "mbpp_sanitized:16", "mbpp_sanitized:285", "mbpp_sanitized:565", "mbpp_sanitized:7", "mbpp_sanitized:101", "mbpp_sanitized:119", "mbpp_sanitized:223", "mbpp_sanitized:597", "mbpp_sanitized:733", "mbpp_sanitized:605", "mbpp_sanitized:256", "mbpp_sanitized:14", "mbpp_sanitized:163", "mbpp_sanitized:458"}
        if not policy.get("frozen") or policy.get("record_schema_version") != "m11.memory.v8r2":
            errors.append("memory_policy_not_frozen")
        if {task.get("task_id") for task in tasks} != expected or not all(task.get("hidden_test_free") and task.get("future_task_blind") for task in tasks):
            errors.append("frozen_public_tasks_invalid")
        for item in input_manifest.get("inputs", []):
            source = ROOT / str(item.get("relative_path"))
            if not source.is_file() or sha(source) != item.get("sha256"):
                errors.append(f"frozen_input_hash_mismatch:{item.get('relative_path')}")
        for item in manifest.get("files", []):
            path = root / str(item.get("relative_path"))
            if not path.is_file() or path.stat().st_size != item.get("size") or sha(path) != item.get("sha256"):
                errors.append(f"artifact_manifest_mismatch:{item.get('relative_path')}")
        for mode in ("text", "protocol"):
            ok, mode_errors = validate_mode(root, mode)
            if not ok:
                errors.extend(mode_errors)
        security = scan_evidence([path for path in root.glob("*.json") if path.name not in {"artifact_manifest.json"}])
        if not security["valid"]:
            errors.append("security_scan_failed")
    else:
        security = {"valid": False, "issue_count": 0, "issues": []}
    result = {
        "schema": "m11.v8r2.windows_independent_verification.v1",
        "local_independent_verification_valid": not errors,
        "errors": errors,
        "security": security,
        "openeuler_v8r2_gate_passed": False,
        "eligible_for_stage3_review": False,
        "reason": "Windows evidence alone is not an openEuler reproduction",
        "metadata_commit_created": False, "stage3_started": False, "freeze_created": False,
        "real_canary_started": False, "ten_task_experiment_started": False,
    }
    output = args.output or root / "LOCAL_INDEPENDENT_VERIFICATION.json"
    output.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result["local_independent_verification_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
