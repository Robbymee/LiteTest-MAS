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
    "official_test_count", "official_test_pass_count", "official_test_pass_rate",
    "message_byte_breakdown",
    "prompt_sha256", "required_task_fields_preserved", "full_description_preserved",
    "prompt_semantic_coverage_rate", "task_description_sha256", "compiled_description_sha256",
    "compiler_fallback_used", "omitted_required_field_count",
    "provider_total_tokens", "request_count", "model_quality_failure", "public_leakage_count",
    "prompt_semantic_coverage", "registration_bytes", "task_registration_bytes",
    "memory_registration_bytes", "capability_registration_bytes", "action_frame_bytes",
    "memory_reference_bytes", "duplicate_registration_count", "duplicate_registration_bytes",
    "sequence_shared_registry_hits", "break_even_round",
}
FORBIDDEN = {"hidden_reference_tests", "candidate_code", "raw_response", "canonical_solution", "private_traceback", "api_key", "authorization"}


def audit(path: Path, *, expected_records: int | None = None) -> dict[str, Any]:
    """Validate public M10 records without requiring model or tokenizer access."""
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    errors: list[str] = []
    required_registrations: set[tuple[str, int]] = set()
    sequence_handshakes: dict[tuple[str, int, str], int] = {}
    task_keys: set[tuple[str, int, str, str]] = set()
    for row in rows:
        if REQUIRED - set(row):
            errors.append("missing_metrics")
        if FORBIDDEN & set(row):
            errors.append("forbidden_field")
        if row.get("binary_wire_bytes") != row.get("control_plane_bytes", -1) + row.get("data_plane_bytes", -1):
            errors.append("wire_partition_mismatch")
        if row.get("semantic_hash_match") is not True:
            errors.append("semantic_hash_mismatch")
        if row.get("unknown_reference_count") != 0:
            errors.append("unknown_reference_nonzero")
        if row.get("required_task_fields_preserved") is not True or row.get("full_description_preserved") is not True:
            errors.append("prompt_required_field_missing")
        if row.get("prompt_semantic_coverage_rate") != 1.0:
            errors.append("prompt_semantic_coverage_incomplete")
        if row.get("prompt_semantic_coverage") != 1.0:
            errors.append("prompt_semantic_coverage_alias_incomplete")
        if row.get("public_leakage_count") != 0:
            errors.append("public_leakage_nonzero")
        task_key = (str(row.get("dataset")), int(row.get("seed", 0)), str(row.get("experiment_group")), str(row.get("task_id")))
        if task_key in task_keys:
            errors.append("duplicate_task_key")
        task_keys.add(task_key)
        key = (row.get("dataset"), int(row.get("seed", 0)), row.get("experiment_group"))
        sequence_handshakes[key] = sequence_handshakes.get(key, 0) + int(row.get("handshake_count", 0) or 0)
        if not isinstance(row.get("message_byte_breakdown"), list):
            errors.append("missing_message_breakdown")
        else:
            detail_sum = sum(item.get("bytes", 0) for item in row["message_byte_breakdown"])
            if detail_sum != row.get("binary_wire_bytes"):
                errors.append("message_breakdown_mismatch")
            for item in row["message_byte_breakdown"]:
                if item.get("registration_required"):
                    reference_id = int(item.get("reference_id", 0) or 0)
                    if reference_id:
                        ref = (str(key), str(item.get("reference_type")), reference_id)
                        if ref in required_registrations:
                            errors.append("duplicate_required_registration")
                        required_registrations.add(ref)
        if int(row.get("round_index", 0)) < 1 or int(row.get("round_index", 0)) > 10:
            errors.append("round_out_of_range")
    if any(count > 1 for count in sequence_handshakes.values()):
        errors.append("sequence_handshake_repeated")
    if expected_records is not None and len(rows) != expected_records:
        errors.append("record_count_mismatch")
    return {
        "valid": not errors,
        "record_count": len(rows),
        "errors": sorted(set(errors)),
        "semantic_hash_match_rate": sum(row.get("semantic_hash_match") is True for row in rows) / len(rows) if rows else 0,
        "infrastructure_failure_count": sum(bool(row.get("infrastructure_failure")) for row in rows),
        "unknown_reference_count": sum(int(row.get("unknown_reference_count", 0) or 0) for row in rows),
        "public_leakage_count": sum(int(row.get("public_leakage_count", 0) or 0) for row in rows),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", required=True)
    parser.add_argument("--expected-records", type=int)
    args = parser.parse_args()
    result = audit(Path(args.records), expected_records=args.expected_records)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
