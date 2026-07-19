from __future__ import annotations

import json
from pathlib import Path

from experiments.m10_runner import run_canary
from experiments.m10_runner import LlamaTokenCounter, load_sequences, run_sequence
from scripts.audit_m10_communication import audit
from scripts.aggregate_m10_results import aggregate, read_records
from scripts.build_m10_figures import build


ROOT = Path(__file__).resolve().parents[1]


def test_m10_mock_canary_and_aggregation_are_independent(tmp_path):
    spec = json.loads((ROOT / "experiments/m10_experiment_spec.json").read_text(encoding="utf-8"))
    result = run_canary(ROOT, spec, tmp_path / "run", backend_name="mock", round_limit=2)
    assert result["record_count"] == 8
    assert result["semantic_hash_match_rate"] == 1.0
    records = read_records(tmp_path / "run" / "records.jsonl")
    aggregate_result = aggregate(records, spec)
    assert aggregate_result["record_count"] == 8
    assert aggregate_result["infrastructure_failure_count"] == 0
    assert aggregate_result["quality_noninferiority_by_comparison"]["C3_vs_C1"]["quality_noninferior_status"] == "unavailable"
    assert any(item["metric"] == "binary_wire_bytes" for item in aggregate_result["paired_bootstrap"])
    assert {row["group"] for row in aggregate_result["communication_cost_model"]} == {"C1", "C2", "C3", "C4"}
    assert "unique_registration_count" in aggregate_result["registration_diagnostics"]


def test_m10_figures_are_written_without_external_plotting_dependency(tmp_path):
    aggregate_result = {
        "curves": {
            "agent_text_tokens": {"C1": [{"round": 1, "cumulative": "unavailable"}]},
            "wire_bytes": {group: [{"round": 1, "cumulative": 10}] for group in ("C1", "C2", "C3", "C4")},
            "incremental_wire_bytes": {group: [{"round": 1, "incremental": 10}] for group in ("C1", "C2", "C3", "C4")},
            "provider_prompt_tokens": {"C1": [{"round": 1, "cumulative": "unavailable"}]},
        }
    }
    names = build(aggregate_result, tmp_path)
    assert len(names) >= 10
    assert all((tmp_path / name).read_text(encoding="utf-8").startswith("<svg") for name in names)


def test_m10_ten_round_cumulative_stats_and_audit(tmp_path):
    tasks = load_sequences(ROOT)["mbpp"]
    records = run_sequence(
        tasks,
        group="C4",
        seed=42,
        experiment_id="m10-ten-round-test",
        backend_name="mock",
        max_tokens=32,
        token_counter=LlamaTokenCounter(),
    )
    path = tmp_path / "records.jsonl"
    path.write_text("".join(json.dumps(row) + "\n" for row in records), encoding="utf-8")
    assert len(records) == 10
    aggregate_result = aggregate(read_records(path), json.loads((ROOT / "experiments/m10_experiment_spec.json").read_text()))
    assert len(aggregate_result["curves"]["wire_bytes"]["C4"]) == 10
    result = audit(path)
    assert result["valid"] is True and result["record_count"] == 10
    assert all("message_byte_breakdown" in row for row in records)
    assert all(sum(item["bytes"] for item in row["message_byte_breakdown"]) == row["binary_wire_bytes"] for row in records)


def test_m10_v3_sequence_registry_deduplicates_receiver_registrations():
    tasks = load_sequences(ROOT)["mbpp"]
    records = run_sequence(
        tasks,
        root=ROOT,
        group="C3",
        seed=42,
        experiment_id="m10-registry-test",
        backend_name="mock",
        max_tokens=32,
        token_counter=LlamaTokenCounter(),
    )
    details = [item for row in records for item in row["message_byte_breakdown"]]
    assert sum(row["handshake_count"] for row in records) == 1
    assert sum(1 for item in details if item["category"] == "capability_registration" and item["registration_required"]) == 1
    assert sum(1 for item in details if item["category"] == "task_registration" and item["registration_required"]) == 10
    assert any(item["category"] == "reference" and item["sequence_registry_hit"] and item["actual_wire_bytes"] == 0 for item in details)
    assert sum(row["unknown_reference_count"] for row in records) == 0
    assert any(item["category"] == "state_full" for item in details)
    assert any(item["category"] == "state_delta" for item in details)


def test_m10_memory_group_reset_does_not_reset_protocol_session():
    tasks = load_sequences(ROOT)["mbpp"]
    records = run_sequence(
        tasks,
        root=ROOT,
        group="C4",
        seed=42,
        experiment_id="m10-memory-reset-test",
        backend_name="mock",
        max_tokens=32,
        token_counter=LlamaTokenCounter(),
    )
    assert sum(row["handshake_count"] for row in records) == 1
    assert records[0]["memory_injected_bytes"] > 0
    assert records[1]["memory_injected_bytes"] > 0
    assert records[5]["memory_injected_bytes"] > 0


def test_m10_quality_noninferiority_is_per_comparison_and_sample_aware(tmp_path):
    spec = json.loads((ROOT / "experiments/m10_experiment_spec.json").read_text(encoding="utf-8"))
    records = []
    for index in range(1, 11):
        for group in ("C1", "C2", "C3", "C4"):
            success = group != "C2" and not (group == "C4" and index == 10)
            records.append({
                "dataset": "mbpp", "seed": 42, "round_index": index, "experiment_group": group,
                "task_id": f"task:{index}", "binary_wire_bytes": 1, "inter_agent_text_tokens": 1,
                "provider_prompt_tokens": 1, "task_success": success,
                "official_test_pass_rate": 1.0 if success else 0.0,
                "semantic_hash_match": True, "infrastructure_failure": False,
            })
    result = aggregate(records, spec)["quality_noninferiority_by_comparison"]
    assert result["C2_vs_C1"]["quality_noninferior_status"] is False
    assert result["C3_vs_C1"]["quality_noninferior_status"] == "insufficient_sample"
    assert result["C4_vs_C1"]["quality_noninferior_status"] is False
    assert result["C3_vs_C1"]["same_success_task_set"] is True
