"""Aggregate independent M10 communication records without inferring missing metrics."""

from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


UNAVAILABLE = "unavailable"
GROUPS = ("C1", "C2", "C3", "C4")


def read_records(path: Path) -> list[dict[str, Any]]:
    """Read public M10 records and reject private result fields."""
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    forbidden = {"hidden_reference_tests", "candidate_code", "raw_response", "canonical_solution", "private_traceback"}
    if any(forbidden & set(row) for row in rows):
        raise ValueError("forbidden M10 public field")
    return rows


def cumulative_curves(records: list[dict[str, Any]], metric: str) -> dict[str, list[dict[str, Any]]]:
    """Build round 1-10 cumulative means while preserving unavailable values."""
    result: dict[str, list[dict[str, Any]]] = {}
    for group in GROUPS:
        grouped: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
        for row in records:
            if row["experiment_group"] == group:
                grouped[(row["dataset"], int(row["seed"]))].append(row)
        curves: list[list[float]] = []
        for rows in grouped.values():
            ordered = sorted(rows, key=lambda item: int(item["round_index"]))
            if all(isinstance(row.get(metric), (int, float)) and not isinstance(row.get(metric), bool) for row in ordered):
                total = 0.0
                curve = []
                for row in ordered:
                    total += float(row[metric])
                    curve.append(total)
                curves.append(curve)
        max_round = max((len(rows) for rows in grouped.values()), default=0)
        result[group] = [
            {"round": index + 1, "cumulative": mean(curve[index] for curve in curves) if curves and all(len(curve) > index for curve in curves) else UNAVAILABLE}
            for index in range(max_round)
        ]
    return result


def incremental_curves(records: list[dict[str, Any]], metric: str) -> dict[str, list[dict[str, Any]]]:
    """Build per-round mean increments without converting unavailable values."""
    result: dict[str, list[dict[str, Any]]] = {}
    for group in GROUPS:
        rows = [row for row in records if row["experiment_group"] == group]
        max_round = max((int(row["round_index"]) for row in rows), default=0)
        result[group] = []
        for round_index in range(1, max_round + 1):
            values = [row.get(metric) for row in rows if int(row["round_index"]) == round_index]
            numeric = [float(value) for value in values if isinstance(value, (int, float)) and not isinstance(value, bool)]
            result[group].append({"round": round_index, "incremental": mean(numeric) if numeric else UNAVAILABLE})
    return result


def paired_bootstrap(deltas: list[float], *, resamples: int, confidence: float, seed: int) -> dict[str, Any]:
    """Return a deterministic paired percentile bootstrap interval."""
    if not deltas:
        return {"mean_difference": UNAVAILABLE, "ci_lower": UNAVAILABLE, "ci_upper": UNAVAILABLE, "paired_count": 0}
    rng = random.Random(seed)
    samples = sorted(mean(rng.choice(deltas) for _ in deltas) for _ in range(resamples))
    lower = int((1 - confidence) / 2 * resamples)
    upper = min(resamples - 1, int((1 + confidence) / 2 * resamples))
    return {"mean_difference": mean(deltas), "ci_lower": samples[lower], "ci_upper": samples[upper], "paired_count": len(deltas)}


def aggregate(records: list[dict[str, Any]], spec: dict[str, Any]) -> dict[str, Any]:
    """Aggregate communication curves, savings, bootstrap, and noninferiority."""
    by_key = {(row["dataset"], row["seed"], row["round_index"], row["experiment_group"]): row for row in records}
    comparisons = []
    for treatment in GROUPS[1:]:
        for metric in ("binary_wire_bytes", "inter_agent_text_tokens", "provider_prompt_tokens", "task_success"):
            deltas = []
            for dataset, seed, round_index, group in by_key:
                if group != "C1":
                    continue
                control = by_key[(dataset, seed, round_index, "C1")].get(metric)
                treated = by_key.get((dataset, seed, round_index, treatment), {}).get(metric)
                if isinstance(control, (int, float)) and not isinstance(control, bool) and isinstance(treated, (int, float)) and not isinstance(treated, bool):
                    deltas.append(float(treated) - float(control))
            result = paired_bootstrap(
                deltas,
                resamples=spec["bootstrap"]["resamples"],
                confidence=spec["bootstrap"]["confidence"],
                seed=spec["bootstrap"]["seed"],
            )
            comparisons.append({"treatment": treatment, "control": "C1", "metric": metric, **result})
    curves = {
        "agent_text_tokens": cumulative_curves(records, "inter_agent_text_tokens"),
        "wire_bytes": cumulative_curves(records, "binary_wire_bytes"),
        "incremental_wire_bytes": incremental_curves(records, "binary_wire_bytes"),
        "provider_prompt_tokens": cumulative_curves(records, "provider_prompt_tokens"),
    }
    savings = []
    baseline = {row["round"]: row["cumulative"] for row in curves["wire_bytes"]["C1"]}
    for group in GROUPS[1:]:
        final = curves["wire_bytes"][group][-1]["cumulative"] if curves["wire_bytes"][group] else UNAVAILABLE
        control = baseline.get(len(curves["wire_bytes"][group]), UNAVAILABLE)
        rate = 1 - final / control if isinstance(final, (int, float)) and isinstance(control, (int, float)) and control else UNAVAILABLE
        savings.append({"group": group, "relative_to": "C1", "wire_byte_saving_rate": rate, "agent_text_token_saving_rate": UNAVAILABLE})
    return {
        "schema_version": "1.0", "record_count": len(records), "curves": curves,
        "savings": savings, "paired_bootstrap": comparisons,
        "noninferiority_margin": spec["bootstrap"]["noninferiority_margin"],
        "quality_noninferior": UNAVAILABLE,
        "semantic_hash_match_rate": mean(float(row["semantic_hash_match"]) for row in records) if records else UNAVAILABLE,
        "infrastructure_failure_count": sum(bool(row["infrastructure_failure"]) for row in records),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", required=True)
    parser.add_argument("--spec", default="experiments/m10_experiment_spec.json")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    result = aggregate(read_records(Path(args.records)), spec)
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"record_count": result["record_count"], "semantic_hash_match_rate": result["semantic_hash_match_rate"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
