"""Audit deterministic seed repeats in public M10 records."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


def audit(records: list[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in records:
        grouped[(str(row["dataset"]), str(row["experiment_group"]), str(row["task_id"]))].append(row)
    clusters = []
    deterministic = 0
    for key, rows in sorted(grouped.items()):
        values = {
            (
                row.get("prompt_sha256"),
                row.get("candidate_sha256"),
                row.get("task_success"),
                row.get("official_test_pass_count"),
                row.get("provider_prompt_tokens"),
                row.get("provider_completion_tokens"),
            )
            for row in rows
        }
        same = len(values) == 1
        deterministic += int(same)
        clusters.append({
            "dataset": key[0],
            "group": key[1],
            "task_id": key[2],
            "seed_count": len(rows),
            "prompt_sha256_by_seed": {str(row["seed"]): row.get("prompt_sha256") for row in rows},
            "candidate_sha256_by_seed": {str(row["seed"]): row.get("candidate_sha256") for row in rows},
            "task_outcome_hash_by_seed": {
                str(row["seed"]): f"{row.get('task_success')}:{row.get('official_test_pass_count')}:{row.get('provider_prompt_tokens')}:{row.get('provider_completion_tokens')}"
                for row in rows
            },
            "provider_usage_equal_across_seeds": len({(row.get("provider_prompt_tokens"), row.get("provider_completion_tokens")) for row in rows}) == 1,
            "deterministic_repeat_detected": same,
            "unique_candidate_count_per_task": len({row.get("candidate_sha256") for row in rows}),
        })
    quality_clusters = {(row["dataset"], row["task_id"]) for row in records}
    group_task_cells = set(grouped)
    return {
        "raw_record_count": len(records),
        "cluster_count": len(grouped),
        "deterministic_repeat_cluster_count": deterministic,
        "seed_output_agreement_rate": deterministic / len(grouped) if grouped else 0,
        "deterministic_repeat_detected": deterministic == len(grouped) if grouped else False,
        "effective_unique_task_count": len(quality_clusters),
        "quality_cluster_count": len(quality_clusters),
        "group_task_cell_count": len(group_task_cells),
        "effective_cluster_count": len(quality_clusters),
        "technical_replicate_count": len(records) - len(grouped),
        "effective_statistical_unit": "task_id_cluster",
        "clusters": clusters,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--records", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    records = [json.loads(line) for line in Path(args.records).read_text(encoding="utf-8").splitlines() if line]
    result = audit(records)
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("raw_record_count", "effective_cluster_count", "seed_output_agreement_rate", "deterministic_repeat_detected")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
