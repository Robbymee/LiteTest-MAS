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


def _numeric(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _metric_value(row: dict[str, Any], metric: str) -> float | None:
    value = row.get(metric)
    if metric == "task_success" and isinstance(value, bool):
        return 1.0 if value else 0.0
    return _numeric(value)


def communication_cost_model(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Estimate fixed H, per-round P, text baseline B, and break-even round."""
    rows: list[dict[str, Any]] = []
    by_group: dict[str, list[dict[str, Any]]] = {group: [] for group in GROUPS}
    for row in records:
        by_group[row["experiment_group"]].append(row)
    baseline_rounds = defaultdict(list)
    for row in by_group["C1"]:
        value = _numeric(row.get("binary_wire_bytes"))
        if value is not None:
            baseline_rounds[int(row["round_index"])].append(value)
    baseline_values = [mean(values) for _, values in sorted(baseline_rounds.items()) if values]
    baseline_b = mean(baseline_values) if baseline_values else UNAVAILABLE
    for group in GROUPS:
        ordered = sorted(by_group[group], key=lambda item: (item["dataset"], int(item["seed"]), int(item["round_index"])))
        if not ordered:
            rows.append({"group": group, "fixed_cost_H": UNAVAILABLE, "per_round_cost_P": UNAVAILABLE, "text_baseline_B": baseline_b, "break_even_round": UNAVAILABLE})
            continue
        first_values = [_numeric(row.get("binary_wire_bytes")) for row in ordered if int(row["round_index"]) == 1]
        later_values = [_numeric(row.get("binary_wire_bytes")) for row in ordered if int(row["round_index"]) > 1]
        if any(value is None for value in first_values + later_values) or not first_values:
            rows.append({"group": group, "fixed_cost_H": UNAVAILABLE, "per_round_cost_P": UNAVAILABLE, "text_baseline_B": baseline_b, "break_even_round": UNAVAILABLE})
            continue
        p = mean(later_values) if later_values else mean(first_values)
        h = mean(first_values) - p
        if group == "C1" or not isinstance(baseline_b, (int, float)) or p >= baseline_b:
            break_even = UNAVAILABLE
        else:
            break_even = max(1, int(h // (baseline_b - p) + (1 if h % (baseline_b - p) else 0)))
        rows.append({"group": group, "fixed_cost_H": h, "per_round_cost_P": p, "text_baseline_B": baseline_b, "break_even_round": break_even})
    return rows


def registration_diagnostics(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize sequence-level registration reuse and duplicate avoidance."""
    unique_refs: set[tuple[str, int]] = set()
    duplicate_count = 0
    duplicate_bytes = 0
    registry_hits = 0
    receiver_bytes: dict[str, int] = defaultdict(int)
    ref_counts: dict[str, int] = defaultdict(int)
    for row in records:
        for item in row.get("message_byte_breakdown", []):
            reference_type = str(item.get("reference_type", "none"))
            reference_id = int(item.get("reference_id", 0) or 0)
            if item.get("registration_required"):
                unique_refs.add((reference_type, reference_id))
                receiver_bytes[str(item.get("receiver", "unknown")).lower()] += int(item.get("actual_wire_bytes", 0) or 0)
                ref_counts[f"{reference_type}:{reference_id}"] += 1
            duplicate_count += 1 if int(item.get("duplicate_registration_bytes", 0) or 0) else 0
            duplicate_bytes += int(item.get("duplicate_registration_bytes", 0) or 0)
            registry_hits += 1 if item.get("sequence_registry_hit") else 0
    total_possible = len(unique_refs) + duplicate_count
    return {
        "unique_registration_count": len(unique_refs),
        "duplicate_registration_count": duplicate_count,
        "duplicate_registration_bytes": duplicate_bytes,
        "registration_deduplication_rate": duplicate_count / total_possible if total_possible else UNAVAILABLE,
        "per_receiver_registration_bytes": dict(sorted(receiver_bytes.items())),
        "per_reference_registration_count": dict(sorted(ref_counts.items())),
        "sequence_shared_registry_hits": registry_hits,
    }


def paired_bootstrap(deltas: list[float], *, resamples: int, confidence: float, seed: int) -> dict[str, Any]:
    """Return a deterministic paired percentile bootstrap interval."""
    if not deltas:
        return {"mean_difference": UNAVAILABLE, "ci_lower": UNAVAILABLE, "ci_upper": UNAVAILABLE, "paired_count": 0}
    rng = random.Random(seed)
    samples = sorted(mean(rng.choice(deltas) for _ in deltas) for _ in range(resamples))
    lower = int((1 - confidence) / 2 * resamples)
    upper = min(resamples - 1, int((1 + confidence) / 2 * resamples))
    return {"mean_difference": mean(deltas), "ci_lower": samples[lower], "ci_upper": samples[upper], "paired_count": len(deltas)}


def cluster_bootstrap(items: dict[str, list[float]], *, resamples: int, confidence: float, seed: int) -> dict[str, Any]:
    """Bootstrap over cluster means, used for repeated task_id across seeds."""
    if not items:
        return {"mean_difference": UNAVAILABLE, "ci_lower": UNAVAILABLE, "ci_upper": UNAVAILABLE, "cluster_count": 0}
    clusters = list(items)
    cluster_means = {key: mean(values) for key, values in items.items() if values}
    rng = random.Random(seed)
    samples = sorted(mean(cluster_means[rng.choice(clusters)] for _ in clusters) for _ in range(resamples))
    lower = int((1 - confidence) / 2 * resamples)
    upper = min(resamples - 1, int((1 + confidence) / 2 * resamples))
    return {"mean_difference": mean(cluster_means.values()), "ci_lower": samples[lower], "ci_upper": samples[upper], "cluster_count": len(clusters)}


def quality_comparisons(records: list[dict[str, Any]], spec: dict[str, Any]) -> dict[str, Any]:
    """Report per-comparison task-level noninferiority without global overclaiming."""
    by_key = {(row["dataset"], row["seed"], row["round_index"], row["experiment_group"]): row for row in records}
    pairs = {"C2_vs_C1": ("C1", "C2"), "C3_vs_C1": ("C1", "C3"), "C4_vs_C1": ("C1", "C4"), "C4_vs_C3": ("C3", "C4")}
    result: dict[str, Any] = {}
    for name, (baseline, treatment) in pairs.items():
        baseline_rows = [row for row in records if row["experiment_group"] == baseline]
        deltas: list[float] = []
        pass_rate_deltas: list[float] = []
        clustered_success: dict[str, list[float]] = defaultdict(list)
        clustered_official: dict[str, list[float]] = defaultdict(list)
        baseline_wins = 0
        treatment_wins = 0
        agreements = 0
        paired = 0
        baseline_success_tasks: set[str] = set()
        treatment_success_tasks: set[str] = set()
        for base in baseline_rows:
            treated = by_key.get((base["dataset"], base["seed"], base["round_index"], treatment))
            if treated is None or not isinstance(base.get("task_success"), bool) or not isinstance(treated.get("task_success"), bool):
                continue
            paired += 1
            base_success = bool(base["task_success"])
            treatment_success = bool(treated["task_success"])
            if base_success:
                baseline_success_tasks.add(base["task_id"])
            if treatment_success:
                treatment_success_tasks.add(treated["task_id"])
            deltas.append((1.0 if treatment_success else 0.0) - (1.0 if base_success else 0.0))
            clustered_success[str(base["task_id"])].append(deltas[-1])
            base_rate = _numeric(base.get("official_test_pass_rate"))
            treatment_rate = _numeric(treated.get("official_test_pass_rate"))
            if base_rate is not None and treatment_rate is not None:
                pass_rate_deltas.append(treatment_rate - base_rate)
                clustered_official[str(base["task_id"])].append(treatment_rate - base_rate)
            if base_success == treatment_success:
                agreements += 1
            elif base_success and not treatment_success:
                baseline_wins += 1
            elif treatment_success and not base_success:
                treatment_wins += 1
        boot = paired_bootstrap(deltas, resamples=spec["bootstrap"]["resamples"], confidence=spec["bootstrap"]["confidence"], seed=spec["bootstrap"]["seed"])
        official_boot = paired_bootstrap(pass_rate_deltas, resamples=spec["bootstrap"]["resamples"], confidence=spec["bootstrap"]["confidence"], seed=spec["bootstrap"]["seed"])
        cluster_boot = cluster_bootstrap(clustered_success, resamples=spec["bootstrap"]["resamples"], confidence=spec["bootstrap"]["confidence"], seed=spec["bootstrap"]["seed"])
        official_cluster_boot = cluster_bootstrap(clustered_official, resamples=spec["bootstrap"]["resamples"], confidence=spec["bootstrap"]["confidence"], seed=spec["bootstrap"]["seed"])
        margin = spec["bootstrap"]["noninferiority_margin"]
        if paired == 0:
            status = UNAVAILABLE
        elif paired < 30 and isinstance(boot["ci_lower"], (int, float)) and boot["ci_lower"] >= margin:
            status = "insufficient_sample"
        elif isinstance(boot["ci_lower"], (int, float)):
            status = bool(boot["ci_lower"] >= margin)
        else:
            status = UNAVAILABLE
        result[name] = {
            "baseline_task_success_rate": sum(1 for row in baseline_rows if row.get("task_success") is True) / len(baseline_rows) if baseline_rows else UNAVAILABLE,
            "treatment_task_success_rate": sum(1 for row in records if row["experiment_group"] == treatment and row.get("task_success") is True) / len([row for row in records if row["experiment_group"] == treatment]) if any(row["experiment_group"] == treatment for row in records) else UNAVAILABLE,
            "observed_delta": mean(deltas) if deltas else UNAVAILABLE,
            "official_test_pass_rate_delta": mean(pass_rate_deltas) if pass_rate_deltas else UNAVAILABLE,
            "quality_margin": margin,
            "paired_success_agreement_rate": agreements / paired if paired else UNAVAILABLE,
            "discordant_baseline_win": baseline_wins,
            "discordant_treatment_win": treatment_wins,
            "paired_bootstrap_ci": {"lower": boot["ci_lower"], "upper": boot["ci_upper"], "paired_count": boot["paired_count"]},
            "paired_bootstrap_95_ci": {"lower": boot["ci_lower"], "upper": boot["ci_upper"], "paired_count": boot["paired_count"]},
            "cluster_bootstrap_95_ci": {"lower": cluster_boot["ci_lower"], "upper": cluster_boot["ci_upper"], "cluster_count": cluster_boot["cluster_count"]},
            "official_test_paired_ci": {"lower": official_boot["ci_lower"], "upper": official_boot["ci_upper"], "paired_count": official_boot["paired_count"]},
            "official_test_cluster_ci": {"lower": official_cluster_boot["ci_lower"], "upper": official_cluster_boot["ci_upper"], "cluster_count": official_cluster_boot["cluster_count"]},
            "quality_noninferior_status": status,
            "successful_task_set_equal": baseline_success_tasks == treatment_success_tasks,
            "same_success_task_set": baseline_success_tasks == treatment_success_tasks,
            "baseline_success_task_ids": sorted(baseline_success_tasks),
            "treatment_success_task_ids": sorted(treatment_success_tasks),
        }
    return result


def aggregate(records: list[dict[str, Any]], spec: dict[str, Any]) -> dict[str, Any]:
    """Aggregate communication curves, savings, bootstrap, and noninferiority."""
    by_key = {(row["dataset"], row["seed"], row["round_index"], row["experiment_group"]): row for row in records}
    comparisons = []
    for treatment in GROUPS[1:]:
        for metric in ("binary_wire_bytes", "inter_agent_text_tokens", "provider_prompt_tokens", "task_success", "official_test_pass_rate"):
            deltas = []
            for dataset, seed, round_index, group in by_key:
                if group != "C1":
                    continue
                control = _metric_value(by_key[(dataset, seed, round_index, "C1")], metric)
                treated = _metric_value(by_key.get((dataset, seed, round_index, treatment), {}), metric)
                if control is not None and treated is not None:
                    deltas.append(treated - control)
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
    per_seed_summary: dict[str, Any] = {}
    for seed in sorted({int(row["seed"]) for row in records}):
        per_seed_summary[str(seed)] = {}
        c1_wire = sum(int(row["binary_wire_bytes"]) for row in records if int(row["seed"]) == seed and row["experiment_group"] == "C1")
        for group in GROUPS:
            rows = [row for row in records if int(row["seed"]) == seed and row["experiment_group"] == group]
            wire = sum(int(row["binary_wire_bytes"]) for row in rows)
            per_seed_summary[str(seed)][group] = {
                "record_count": len(rows),
                "wire_bytes": wire,
                "wire_saving_vs_C1": 1 - wire / c1_wire if group != "C1" and c1_wire else UNAVAILABLE,
                "provider_prompt_tokens": sum(int(row["provider_prompt_tokens"]) for row in rows if isinstance(row.get("provider_prompt_tokens"), int)),
                "provider_completion_tokens": sum(int(row["provider_completion_tokens"]) for row in rows if isinstance(row.get("provider_completion_tokens"), int)),
                "task_success": sum(row.get("task_success") is True for row in rows),
                "official_test_pass_count": sum(int(row["official_test_pass_count"]) for row in rows if isinstance(row.get("official_test_pass_count"), int)),
                "official_test_count": sum(int(row["official_test_count"]) for row in rows if isinstance(row.get("official_test_count"), int)),
            }
    per_dataset_summary: dict[str, Any] = {}
    for dataset in sorted({str(row["dataset"]) for row in records}):
        per_dataset_summary[dataset] = {}
        c1_wire = sum(int(row["binary_wire_bytes"]) for row in records if row["dataset"] == dataset and row["experiment_group"] == "C1")
        for group in GROUPS:
            rows = [row for row in records if row["dataset"] == dataset and row["experiment_group"] == group]
            wire = sum(int(row["binary_wire_bytes"]) for row in rows)
            per_dataset_summary[dataset][group] = {
                "record_count": len(rows),
                "wire_bytes": wire,
                "wire_saving_vs_C1": 1 - wire / c1_wire if group != "C1" and c1_wire else UNAVAILABLE,
                "provider_prompt_tokens": sum(int(row["provider_prompt_tokens"]) for row in rows if isinstance(row.get("provider_prompt_tokens"), int)),
                "provider_completion_tokens": sum(int(row["provider_completion_tokens"]) for row in rows if isinstance(row.get("provider_completion_tokens"), int)),
                "task_success": sum(row.get("task_success") is True for row in rows),
                "official_test_pass_count": sum(int(row["official_test_pass_count"]) for row in rows if isinstance(row.get("official_test_pass_count"), int)),
                "official_test_count": sum(int(row["official_test_count"]) for row in rows if isinstance(row.get("official_test_count"), int)),
            }
    savings_ci = []
    for treatment in GROUPS[1:]:
        deltas = []
        clusters: dict[str, list[float]] = defaultdict(list)
        for seed in sorted({int(row["seed"]) for row in records}):
            c1 = sum(int(row["binary_wire_bytes"]) for row in records if int(row["seed"]) == seed and row["experiment_group"] == "C1")
            tx = sum(int(row["binary_wire_bytes"]) for row in records if int(row["seed"]) == seed and row["experiment_group"] == treatment)
            if c1:
                value = 1 - tx / c1
                deltas.append(value)
                clusters[str(seed)].append(value)
        boot = paired_bootstrap(deltas, resamples=spec["bootstrap"]["resamples"], confidence=spec["bootstrap"]["confidence"], seed=spec["bootstrap"]["seed"])
        savings_ci.append({"group": treatment, "relative_to": "C1", "wire_saving_mean": boot["mean_difference"], "wire_saving_ci": {"lower": boot["ci_lower"], "upper": boot["ci_upper"], "paired_count": boot["paired_count"]}})
    communication_breakdown = {
        group: {
            "wire_bytes": sum(int(row["binary_wire_bytes"]) for row in records if row["experiment_group"] == group),
            "control_plane_bytes": sum(int(row.get("control_plane_bytes", 0)) for row in records if row["experiment_group"] == group),
            "data_plane_bytes": sum(int(row.get("data_plane_bytes", 0)) for row in records if row["experiment_group"] == group),
            "registration_bytes": sum(int(row.get("registration_bytes", row.get("reference_registration_bytes", 0))) for row in records if row["experiment_group"] == group),
            "duplicate_registration_bytes": sum(int(row.get("duplicate_registration_bytes", 0)) for row in records if row["experiment_group"] == group),
        }
        for group in GROUPS
    }
    return {
        "schema_version": "1.0", "record_count": len(records), "curves": curves,
        "savings": savings, "paired_bootstrap": comparisons,
        "communication_cost_model": communication_cost_model(records),
        "registration_diagnostics": registration_diagnostics(records),
        "quality_noninferiority_by_comparison": quality_comparisons(records, spec),
        "per_seed_summary": per_seed_summary,
        "per_dataset_summary": per_dataset_summary,
        "wire_savings_ci": savings_ci,
        "communication_breakdown": communication_breakdown,
        "noninferiority_margin": spec["bootstrap"]["noninferiority_margin"],
        "semantic_hash_match_rate": mean(float(row["semantic_hash_match"]) for row in records) if records else UNAVAILABLE,
        "infrastructure_failure_count": sum(bool(row["infrastructure_failure"]) for row in records),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", required=True)
    parser.add_argument("--spec", default="experiments/m10_experiment_spec.json")
    parser.add_argument("--output", required=True)
    parser.add_argument("--bootstrap-iterations", type=int)
    parser.add_argument("--cluster-key", default="task_id")
    args = parser.parse_args()
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    if args.bootstrap_iterations:
        spec.setdefault("bootstrap", {})["resamples"] = args.bootstrap_iterations
    result = aggregate(read_records(Path(args.records)), spec)
    output = Path(args.output)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    (output.parent / "bootstrap.json").write_text(json.dumps({"paired_bootstrap": result["paired_bootstrap"], "wire_savings_ci": result["wire_savings_ci"]}, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (output.parent / "paired_quality.json").write_text(json.dumps(result["quality_noninferiority_by_comparison"], ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (output.parent / "communication_breakdown.json").write_text(json.dumps(result["communication_breakdown"], ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (output.parent / "per_seed_summary.json").write_text(json.dumps(result["per_seed_summary"], ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (output.parent / "per_dataset_summary.json").write_text(json.dumps(result["per_dataset_summary"], ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"record_count": result["record_count"], "semantic_hash_match_rate": result["semantic_hash_match_rate"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
