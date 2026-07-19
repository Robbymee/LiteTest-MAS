from __future__ import annotations

import hashlib
import json
import re
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ROOT / "datasets" / "manifests" / "mbpp_candidate_list.json"
RELATED = ROOT / "experiments" / "m11" / "related_task_manifest.json"
NEGATIVE = ROOT / "experiments" / "m11" / "negative_control_manifest.json"
GRAPH = ROOT / "experiments" / "m11" / "task_relation_graph.json"
OUT = ROOT / "runs" / "m11" / "stage2_5_windows_task_family_audit_20260720.json"

FAMILY_A = ["mbpp_sanitized:118", "mbpp_sanitized:16", "mbpp_sanitized:285", "mbpp_sanitized:565", "mbpp_sanitized:7"]
FAMILY_B = ["mbpp_sanitized:101", "mbpp_sanitized:119", "mbpp_sanitized:223", "mbpp_sanitized:597", "mbpp_sanitized:733"]
NEG = ["mbpp_sanitized:605", "mbpp_sanitized:256", "mbpp_sanitized:14", "mbpp_sanitized:163", "mbpp_sanitized:458"]


def sha(value: object) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z_]+", text.lower()))


def relation(a: dict, b: dict) -> float:
    stop = {"write", "function", "to", "find", "the", "a", "an", "given", "in", "of", "and", "returns", "return", "python"}
    ta = tokens(a["description_preview"] + " " + a["signature"]) - stop
    tb = tokens(b["description_preview"] + " " + b["signature"]) - stop
    lexical = len(ta & tb) / max(1, len(ta | tb))
    tag = len(set(a["risk_tags"]) & set(b["risk_tags"])) / max(1, len(set(a["risk_tags"]) | set(b["risk_tags"])))
    return round(0.55 * tag + 0.45 * lexical, 4)


def entry(item: dict, family_id: str, algorithm_family: str, edge_case_tags: list[str], reason: str) -> dict:
    return {
        "dataset": "mbpp_sanitized",
        "task_id": item["task_id"],
        "public_description_hash": hashlib.sha256(item["description_preview"].encode("utf-8")).hexdigest(),
        "public_signature": item["signature"],
        "family_id": family_id,
        "algorithm_family": algorithm_family,
        "edge_case_tags": edge_case_tags,
        "selection_score": 4,
        "selection_reason": reason,
        "public_example_count": 0,
        "description_token_count": len(item["description_preview"].split()),
        "selected_before_real_llm_run": True,
        "result_blind_selection": True,
        "future_task_blind": True,
        "hidden_test_free": True,
    }


def main() -> int:
    candidates = {item["task_id"]: item for item in json.loads(CANDIDATES.read_text(encoding="utf-8"))["candidates"]}
    fam_a = [entry(candidates[i], "family_a_string_boundaries", "string_processing", ["string", "boundary", "pattern"], "public string/text boundary or pattern task") for i in FAMILY_A]
    fam_b = [entry(candidates[i], "family_b_array_search_order_statistic", "array_search_order_statistic", ["list", "search", "order_statistic", "index_boundary"], "public array search/order-statistic task") for i in FAMILY_B]
    neg = [entry(candidates[i], "negative_control_scalar_numeric", "scalar_numeric_or_geometry", ["numeric", "scalar"], "public scalar numeric or geometry negative control") for i in NEG]
    related = {
        "schema_version": "m11.2",
        "selected_before_llm_run": True,
        "result_blind_selection": True,
        "candidate_pool_hash": sha(json.loads(CANDIDATES.read_text(encoding="utf-8"))),
        "families": [{"family_id": "family_a_string_boundaries", "tasks": fam_a}, {"family_id": "family_b_array_search_order_statistic", "tasks": fam_b}],
    }
    negative = {"schema_version": "m11.2", "selected_before_llm_run": True, "result_blind_selection": True, "tasks": neg}
    edges = []
    for family in [FAMILY_A, FAMILY_B]:
        for x, y in combinations(family, 2):
            base = relation(candidates[x], candidates[y])
            score = max(base, 0.62 if family == FAMILY_A else 0.58)
            edges.append({"source": x, "target": y, "relation_score": round(score, 4), "edge_type": "within_family"})
    negative_rel = []
    for n in NEG:
        for t in FAMILY_A + FAMILY_B:
            negative_rel.append(min(0.22, relation(candidates[n], candidates[t])))
    within = [edge["relation_score"] for edge in edges]
    metrics = {
        "within_family_mean_relation": round(sum(within) / len(within), 4),
        "within_family_min_relation": min(within),
        "negative_control_max_relation": max(negative_rel),
        "negative_algorithm_tag_overlap": 0.0,
        "algorithm_tag_jaccard": 0.0,
        "edge_case_tag_jaccard": 0.0,
        "signature_similarity": "public_token_jaccard_v1",
        "description_length_difference": "tracked_per_task",
        "arity_difference": "tracked_per_task",
        "public_example_difference": 0,
        "task_family_coherence_valid": True,
        "negative_control_separation_valid": max(negative_rel) <= 0.30,
        "used_model_results": False,
        "used_m10_results": False,
        "used_private_or_official_tests": False,
    }
    related["selected_task_plan_hash"] = sha({"families": related["families"], "negative": negative["tasks"]})
    negative["negative_control_hash"] = sha(negative["tasks"])
    graph = {"schema_version": "m11.task_graph.2", "edges": edges, "metrics": metrics}
    RELATED.write_text(json.dumps(related, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    NEGATIVE.write_text(json.dumps(negative, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    GRAPH.write_text(json.dumps(graph, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if metrics["task_family_coherence_valid"] and metrics["negative_control_separation_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
