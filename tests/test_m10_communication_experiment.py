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
    assert aggregate_result["quality_noninferior"] == "unavailable"
    assert any(item["metric"] == "binary_wire_bytes" for item in aggregate_result["paired_bootstrap"])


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
    assert len(names) == 5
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
