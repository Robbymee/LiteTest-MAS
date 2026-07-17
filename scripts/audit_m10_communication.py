"""Audit independent M10 communication records and metric invariants."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


REQUIRED = {
    "inter_agent_text_characters", "inter_agent_text_tokens", "llm_visible_context_tokens",
    "provider_prompt_tokens", "provider_completion_tokens", "binary_wire_bytes",
    "control_plane_bytes", "data_plane_bytes", "protocol_header_bytes", "handshake_count",
    "handshake_bytes", "reference_registration_bytes", "repeated_context_bytes",
    "deduplicated_context_bytes", "state_full_bytes", "state_delta_bytes",
    "memory_injected_bytes", "provider_latency_seconds", "total_wall_time", "task_success",
    "semantic_hash_match", "unknown_reference_count", "fallback_count",
}
FORBIDDEN = {"hidden_reference_tests", "candidate_code", "raw_response", "canonical_solution", "private_traceback", "api_key", "authorization"}


def audit(path: Path) -> dict[str, Any]:
    """Validate public M10 records without requiring model or tokenizer access."""
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    errors: list[str] = []
    for row in rows:
        if REQUIRED - set(row):
            errors.append("missing_metrics")
        if FORBIDDEN & set(row):
            errors.append("forbidden_field")
        if row.get("binary_wire_bytes") != row.get("control_plane_bytes", -1) + row.get("data_plane_bytes", -1):
            errors.append("wire_partition_mismatch")
        if row.get("semantic_hash_match") is not True:
            errors.append("semantic_hash_mismatch")
        if int(row.get("round_index", 0)) < 1 or int(row.get("round_index", 0)) > 10:
            errors.append("round_out_of_range")
    return {
        "valid": not errors,
        "record_count": len(rows),
        "errors": sorted(set(errors)),
        "semantic_hash_match_rate": sum(row.get("semantic_hash_match") is True for row in rows) / len(rows) if rows else 0,
        "infrastructure_failure_count": sum(bool(row.get("infrastructure_failure")) for row in rows),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", required=True)
    args = parser.parse_args()
    result = audit(Path(args.records))
    print(json.dumps(result, sort_keys=True))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
