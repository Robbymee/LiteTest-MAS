import json
from pathlib import Path


def test_task_family_b_is_array_search_order_statistic():
    manifest = json.loads(Path("experiments/m11/related_task_manifest.json").read_text(encoding="utf-8"))
    family_b = next(f for f in manifest["families"] if f["family_id"] == "family_b_array_search_order_statistic")
    ids = {t["task_id"] for t in family_b["tasks"]}
    assert ids == {"mbpp_sanitized:101", "mbpp_sanitized:119", "mbpp_sanitized:223", "mbpp_sanitized:597", "mbpp_sanitized:733"}
    assert all(t["result_blind_selection"] and t["hidden_test_free"] for t in family_b["tasks"])

