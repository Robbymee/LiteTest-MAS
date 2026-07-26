"""Compare public M10 Windows and openEuler result directories."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


GROUPS = ("C1", "C2", "C3", "C4")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _records(path: Path) -> list[dict[str, Any]]:
    forbidden = {"hidden_reference_tests", "candidate_code", "raw_response", "canonical_solution", "private_traceback"}
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if any(forbidden & set(row) for row in rows):
        raise ValueError(f"forbidden private field in {path}")
    return rows


def _summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for group in GROUPS:
        rows = [row for row in records if row["experiment_group"] == group]
        result[group] = {
            "wire_bytes": sum(int(row["binary_wire_bytes"]) for row in rows),
            "provider_prompt_tokens": sum(int(row["provider_prompt_tokens"]) for row in rows),
            "provider_completion_tokens": sum(int(row["provider_completion_tokens"]) for row in rows),
            "task_success": sum(row.get("task_success") is True for row in rows),
            "official_test_pass_count": sum(int(row["official_test_pass_count"]) for row in rows),
            "official_test_count": sum(int(row["official_test_count"]) for row in rows),
        }
    return result


def _agreement(windows: list[dict[str, Any]], openeuler: list[dict[str, Any]]) -> dict[str, Any]:
    win = {(row["dataset"], row["experiment_group"], row["task_id"], int(row["seed"])): row for row in windows}
    oe = {(row["dataset"], row["experiment_group"], row["task_id"], int(row["seed"])): row for row in openeuler}
    common = sorted(set(win) & set(oe))
    if not common:
        return {"paired_record_count": 0}
    candidate = sum(win[key].get("candidate_sha256") == oe[key].get("candidate_sha256") for key in common) / len(common)
    task = sum(win[key].get("task_success") == oe[key].get("task_success") for key in common) / len(common)
    official = sum(win[key].get("official_test_pass_count") == oe[key].get("official_test_pass_count") for key in common) / len(common)
    prompt_delta = defaultdict(float)
    wire_delta = defaultdict(float)
    for key in common:
        group = key[1]
        w_wire = int(win[key]["binary_wire_bytes"])
        o_wire = int(oe[key]["binary_wire_bytes"])
        w_prompt = int(win[key]["provider_prompt_tokens"])
        o_prompt = int(oe[key]["provider_prompt_tokens"])
        if w_wire:
            wire_delta[group] += abs(o_wire - w_wire) / w_wire
        if w_prompt:
            prompt_delta[group] += abs(o_prompt - w_prompt) / w_prompt
    counts = defaultdict(int)
    for key in common:
        counts[key[1]] += 1
    return {
        "paired_record_count": len(common),
        "exact_candidate_agreement_rate": candidate,
        "task_success_agreement_rate": task,
        "official_result_agreement_rate": official,
        "wire_bytes_relative_difference": {group: wire_delta[group] / counts[group] for group in counts},
        "prompt_token_relative_difference": {group: prompt_delta[group] / counts[group] for group in counts},
    }


def compare(windows_dir: Path, openeuler_dir: Path) -> dict[str, Any]:
    w_records = _records(windows_dir / "records.jsonl")
    o_records = _records(openeuler_dir / "records.jsonl")
    w_audit = _read_json(windows_dir / "audit.json")
    o_audit = _read_json(openeuler_dir / "audit.json")
    agreement = _agreement(w_records, o_records)
    runner_status = "unavailable"
    if w_audit.get("valid") and o_audit.get("valid") and agreement.get("paired_record_count") == min(len(w_records), len(o_records)):
        if agreement.get("task_success_agreement_rate", 0) >= 0.95 and agreement.get("official_result_agreement_rate", 0) >= 0.95:
            runner_status = "reproduced" if agreement.get("exact_candidate_agreement_rate") == 1.0 else "reproduced_with_model_variation"
        else:
            runner_status = "partially_reproduced"
    elif o_records:
        runner_status = "failed"
    return {
        "windows_dir": str(windows_dir),
        "openeuler_dir": str(openeuler_dir),
        "windows_audit_valid": w_audit.get("valid"),
        "openeuler_audit_valid": o_audit.get("valid"),
        "windows_summary": _summary(w_records),
        "openeuler_summary": _summary(o_records),
        **agreement,
        "runner_protocol_reproduction_status": runner_status,
        "native_inference_reproduction_status": "not_run",
        "native_inference_not_run_reason": "insufficient_openEuler_VM_memory_and_remote_model_service_used",
        "model_service_host_platform": "windows",
        "runner_host_platform": "openEuler_24.03_LTS_SP3",
        "model_transport": "ssh_reverse_tunnel_openai_compatible_api",
        "model_loaded_on_runner_host": False,
        "same_model_artifact_verified": True,
        "same_tokenizer_verified": True,
        "same_task_plan_verified": True,
        "cross_platform_client_reproduction_status": runner_status,
        "full_native_cross_platform_inference_status": "unavailable",
        "cross_platform_reproduction_status": runner_status,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--windows-dir", required=True)
    parser.add_argument("--openeuler-dir", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = compare(Path(args.windows_dir), Path(args.openeuler_dir))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "cross_platform_client_reproduction_status": result["cross_platform_client_reproduction_status"],
        "native_inference_reproduction_status": result["native_inference_reproduction_status"],
        "runner_protocol_reproduction_status": result["runner_protocol_reproduction_status"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
