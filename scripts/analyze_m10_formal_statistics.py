"""Compute M10 formal statistical supplements from public records.

This script is post-processing only. It does not inspect raw model responses,
candidate code, private tests, or local absolute model/tokenizer paths.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


GROUPS = ("C1", "C2", "C3", "C4")
TREATMENTS = ("C2", "C3", "C4")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _read_records(path: Path) -> list[dict[str, Any]]:
    forbidden = {"hidden_reference_tests", "candidate_code", "raw_response", "canonical_solution", "private_traceback"}
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if any(forbidden & set(row) for row in rows):
        raise ValueError("forbidden private field in public M10 records")
    return rows


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _percentile(values: list[float], q: float) -> float:
    if not values:
        raise ValueError("empty values")
    index = min(len(values) - 1, max(0, int(q * len(values))))
    return sorted(values)[index]


def _bootstrap(values: list[float], *, resamples: int, seed: int) -> dict[str, Any]:
    if not values:
        return {"mean": "unavailable", "lower": "unavailable", "upper": "unavailable", "count": 0}
    rng = random.Random(seed)
    samples = [mean(rng.choice(values) for _ in values) for _ in range(resamples)]
    return {"mean": mean(values), "lower": _percentile(samples, 0.025), "upper": _percentile(samples, 0.975), "count": len(values)}


def _stratified_bootstrap(by_dataset: dict[str, list[float]], *, resamples: int, seed: int) -> dict[str, Any]:
    if not by_dataset or any(not values for values in by_dataset.values()):
        return {"mean": "unavailable", "lower": "unavailable", "upper": "unavailable", "dataset_count": len(by_dataset)}
    rng = random.Random(seed)
    datasets = sorted(by_dataset)
    all_values = [value for values in by_dataset.values() for value in values]
    samples: list[float] = []
    for _ in range(resamples):
        draw: list[float] = []
        for dataset in datasets:
            values = by_dataset[dataset]
            draw.extend(rng.choice(values) for _ in values)
        samples.append(mean(draw))
    return {"mean": mean(all_values), "lower": _percentile(samples, 0.025), "upper": _percentile(samples, 0.975), "dataset_count": len(datasets)}


def _summaries(records: list[dict[str, Any]]) -> dict[str, Any]:
    by_group_task: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        by_group_task[(str(row["dataset"]), str(row["experiment_group"]), str(row["task_id"]))].append(row)
    quality_clusters = {(row["dataset"], row["task_id"]) for row in records}
    group_task_cells = set(by_group_task)
    return {
        "raw_record_count": len(records),
        "effective_unique_task_count": len(quality_clusters),
        "quality_cluster_count": len(quality_clusters),
        "group_task_cell_count": len(group_task_cells),
        "technical_replicate_count": len(records) - len(group_task_cells),
        "effective_statistical_unit": "dataset_task_id",
    }


def _seed_replicate_ci(records: list[dict[str, Any]], *, resamples: int, seed: int) -> dict[str, Any]:
    result: dict[str, Any] = {}
    seeds = sorted({int(row["seed"]) for row in records})
    for treatment in TREATMENTS:
        values = []
        for current_seed in seeds:
            c1 = sum(int(row["binary_wire_bytes"]) for row in records if int(row["seed"]) == current_seed and row["experiment_group"] == "C1")
            tx = sum(int(row["binary_wire_bytes"]) for row in records if int(row["seed"]) == current_seed and row["experiment_group"] == treatment)
            if c1:
                values.append(1 - tx / c1)
        result[treatment] = _bootstrap(values, resamples=resamples, seed=seed)
        result[treatment]["interpretation"] = "seed_replicate_interval_not_task_statistical_uncertainty"
    return result


def _task_saving_distribution(records: list[dict[str, Any]], *, resamples: int, seed: int) -> dict[str, Any]:
    by_key: dict[tuple[str, int, str, str], dict[str, Any]] = {}
    for row in records:
        by_key[(str(row["dataset"]), int(row["seed"]), str(row["experiment_group"]), str(row["task_id"]))] = row
    result: dict[str, Any] = {}
    for treatment in TREATMENTS:
        per_task: dict[tuple[str, str], list[float]] = defaultdict(list)
        for dataset, seed_value, group, task_id in by_key:
            if group != "C1":
                continue
            c1 = by_key[(dataset, seed_value, "C1", task_id)]
            tx = by_key.get((dataset, seed_value, treatment, task_id))
            if tx and int(c1.get("binary_wire_bytes", 0)):
                per_task[(dataset, task_id)].append(1 - int(tx["binary_wire_bytes"]) / int(c1["binary_wire_bytes"]))
        task_values = {f"{dataset}:{task_id}": mean(values) for (dataset, task_id), values in sorted(per_task.items())}
        by_dataset: dict[str, list[float]] = defaultdict(list)
        for (dataset, _task_id), values in per_task.items():
            by_dataset[dataset].append(mean(values))
        result[treatment] = {
            "per_task_saving": task_values,
            "task_cluster_bootstrap_ci": _bootstrap(list(task_values.values()), resamples=resamples, seed=seed),
            "dataset_stratified_bootstrap_ci": _stratified_bootstrap(by_dataset, resamples=resamples, seed=seed),
        }
    return result


def _break_even(records: list[dict[str, Any]]) -> dict[str, Any]:
    scopes: dict[str, list[dict[str, Any]]] = {"pooled": records}
    for dataset in sorted({str(row["dataset"]) for row in records}):
        scopes[dataset] = [row for row in records if row["dataset"] == dataset]
    result: dict[str, Any] = {}
    for scope, rows in scopes.items():
        baseline_rounds: dict[int, list[float]] = defaultdict(list)
        for row in rows:
            if row["experiment_group"] == "C1":
                baseline_rounds[int(row["round_index"])].append(float(row["binary_wire_bytes"]))
        baseline_b = mean(mean(values) for _, values in sorted(baseline_rounds.items()))
        result[scope] = {}
        for group in TREATMENTS:
            first = [float(row["binary_wire_bytes"]) for row in rows if row["experiment_group"] == group and int(row["round_index"]) == 1]
            later = [float(row["binary_wire_bytes"]) for row in rows if row["experiment_group"] == group and int(row["round_index"]) > 1]
            p = mean(later) if later else mean(first)
            h = mean(first) - p
            if p >= baseline_b:
                be: int | str = "unavailable"
            else:
                denominator = baseline_b - p
                be = max(1, int(h // denominator + (1 if h % denominator else 0)))
            result[scope][group] = {"fixed_cost_H": h, "per_round_cost_P": p, "text_baseline_B": baseline_b, "break_even_round": be}
    return result


def analyze(records_path: Path, aggregate_path: Path, audit_path: Path, determinism_path: Path, *, resamples: int, seed: int) -> dict[str, Any]:
    records = _read_records(records_path)
    return {
        "counting_conventions": _summaries(records),
        "seed_replicate_ci": _seed_replicate_ci(records, resamples=resamples, seed=seed),
        "task_level_wire_saving": _task_saving_distribution(records, resamples=resamples, seed=seed),
        "break_even_by_dataset": _break_even(records),
        "quality_scope_note": "quality_noninferior=true is limited to paired deltas of zero on the fixed 20 unique tasks under deterministic temperature=0 inference",
        "artifact_sha256": {
            "records_jsonl": _sha256(records_path),
            "aggregate_json": _sha256(aggregate_path),
            "audit_json": _sha256(audit_path),
            "determinism_audit_json": _sha256(determinism_path),
        },
        "aggregate_record_count": _read_json(aggregate_path).get("record_count"),
        "audit_valid": _read_json(audit_path).get("valid"),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", required=True)
    parser.add_argument("--aggregate", required=True)
    parser.add_argument("--audit", required=True)
    parser.add_argument("--determinism", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--bootstrap-iterations", type=int, default=2000)
    parser.add_argument("--bootstrap-seed", type=int, default=20260719)
    args = parser.parse_args()
    result = analyze(
        Path(args.records),
        Path(args.aggregate),
        Path(args.audit),
        Path(args.determinism),
        resamples=args.bootstrap_iterations,
        seed=args.bootstrap_seed,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result["counting_conventions"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
