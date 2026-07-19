"""Verify public M10 result artifacts without rerunning LLM experiments."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main() -> int:
    checks = []
    win = ROOT / "runs/m10/formal_cross_dataset_240_20260719"
    oe = ROOT / "runs/m10/openeuler_formal_cross_dataset_240_20260720"
    cmp_path = ROOT / "runs/m10/cross_platform_comparison_20260720.json"
    for directory in (win, oe):
        records = directory / "records.jsonl"
        audit = read_json(directory / "audit.json")
        aggregate = read_json(directory / "aggregate.json")
        checks.append(records.exists() and len(records.read_text(encoding="utf-8").splitlines()) == 240)
        checks.append(audit.get("valid") is True)
        checks.append(audit.get("semantic_hash_match_rate") == 1.0)
        checks.append(audit.get("unknown_reference_count") == 0)
        checks.append(audit.get("public_leakage_count") == 0)
        checks.append(aggregate.get("record_count") == 240)
    comparison = read_json(cmp_path)
    checks.append(comparison.get("runner_protocol_reproduction_status") == "reproduced")
    checks.append(comparison.get("native_inference_reproduction_status") == "not_run")
    checks.append(comparison.get("task_success_agreement_rate") == 1.0)
    checks.append(comparison.get("official_result_agreement_rate") == 1.0)
    print(json.dumps({
        "valid": all(checks),
        "windows_records_sha256": sha256(win / "records.jsonl"),
        "openeuler_records_sha256": sha256(oe / "records.jsonl"),
        "comparison_sha256": sha256(cmp_path),
    }, sort_keys=True))
    return 0 if all(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
