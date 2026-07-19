from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def read_tasks(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def public_view(task: dict[str, Any]) -> dict[str, Any]:
    ctx = task.get("agent_visible_context") or {}
    desc = ctx.get("task_description") or task.get("task_description", "")
    return {
        "dataset": task.get("source_dataset"),
        "task_id": task["task_id"],
        "public_description_hash": hashlib.sha256(desc.encode("utf-8")).hexdigest(),
        "public_signature": ctx.get("signature") or task.get("signature", ""),
        "description": desc,
        "function_name": ctx.get("function_name") or task.get("function_name", ""),
        "risk_tags": task.get("risk_tags", []),
        "public_example_count": desc.count(">>>") + desc.lower().count("assert "),
        "description_token_count": len(desc.split()),
    }


def score(task: dict[str, Any], keywords: set[str]) -> int:
    text = f"{task['description']} {task['public_signature']} {' '.join(task['risk_tags'])}".lower()
    return sum(1 for kw in keywords if kw in text)


def record(task: dict[str, Any], family_id: str, algorithm_family: str, tags: list[str], selection_score: int, reason: str) -> dict[str, Any]:
    return {
        "dataset": task["dataset"],
        "task_id": task["task_id"],
        "public_description_hash": task["public_description_hash"],
        "public_signature": task["public_signature"],
        "family_id": family_id,
        "algorithm_family": algorithm_family,
        "edge_case_tags": tags,
        "selection_score": selection_score,
        "selection_reason": reason,
        "public_example_count": task["public_example_count"],
        "description_token_count": task["description_token_count"],
        "selected_before_real_llm_run": True,
        "result_blind_selection": True,
        "future_task_blind": True,
        "hidden_test_free": True,
    }


def main() -> int:
    tasks = [public_view(t) for t in read_tasks(ROOT / "datasets/processed/mbpp/mbpp_tasks.jsonl")]
    string_keywords = {"string", "text", "prefix", "suffix", "substring", "split", "join", "character", "palindrome"}
    list_keywords = {"list", "array", "sequence", "sort", "filter", "element", "duplicate", "sum", "count"}
    negative_keywords = {"prime", "number", "tree", "matrix", "geometry", "graph", "integer"}

    strings = sorted(((score(t, string_keywords), t) for t in tasks), key=lambda x: (-x[0], x[1]["task_id"]))[:5]
    lists = sorted(((score(t, list_keywords), t) for t in tasks if t["task_id"] not in {x[1]["task_id"] for x in strings}), key=lambda x: (-x[0], x[1]["task_id"]))[:5]
    used = {x[1]["task_id"] for x in strings + lists}
    negatives = sorted(((score(t, negative_keywords), t) for t in tasks if t["task_id"] not in used), key=lambda x: (-x[0], x[1]["task_id"]))[:5]

    related = {
        "schema_version": "m11.1",
        "selected_before_llm_run": True,
        "candidate_pool_hash": hashlib.sha256(json.dumps([t["task_id"] for t in tasks], sort_keys=True).encode()).hexdigest(),
        "families": [
            {
                "family_id": "family_a_string_boundaries",
                "tasks": [record(t, "family_a_string_boundaries", "string_processing", ["string", "boundary"], s, "public keyword match on string/text/pattern fields") for s, t in strings],
            },
            {
                "family_id": "family_b_sequence_aggregation",
                "tasks": [record(t, "family_b_sequence_aggregation", "sequence_processing", ["list", "aggregation"], s, "public keyword match on list/array/sequence fields") for s, t in lists],
            },
        ],
    }
    negative = {
        "schema_version": "m11.1",
        "selected_before_llm_run": True,
        "tasks": [record(t, "negative_control", "unrelated_public_algorithm_family", ["negative_control"], s, "public keyword negative-control selection with different algorithm family") for s, t in negatives],
    }
    related["selected_task_plan_hash"] = hashlib.sha256(json.dumps(related, sort_keys=True).encode()).hexdigest()
    negative["negative_control_hash"] = hashlib.sha256(json.dumps(negative, sort_keys=True).encode()).hexdigest()
    (ROOT / "experiments/m11/related_task_manifest.json").write_text(json.dumps(related, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "experiments/m11/negative_control_manifest.json").write_text(json.dumps(negative, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    graph = {
        "schema_version": "m11.1",
        "family_assignment_hash": hashlib.sha256(json.dumps({"related": related, "negative": negative}, sort_keys=True).encode()).hexdigest(),
        "nodes": [task["task_id"] for fam in related["families"] for task in fam["tasks"]] + [task["task_id"] for task in negative["tasks"]],
        "edges": [],
    }
    (ROOT / "experiments/m11/task_relation_graph.json").write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"related_task_plan_hash": related["selected_task_plan_hash"], "negative_control_hash": negative["negative_control_hash"], "family_assignment_hash": graph["family_assignment_hash"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
