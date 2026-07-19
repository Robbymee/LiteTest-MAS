import json
from pathlib import Path


def test_negative_control_excludes_list_and_string_core_tasks():
    manifest = json.loads(Path("experiments/m11/negative_control_manifest.json").read_text(encoding="utf-8"))
    ids = {t["task_id"] for t in manifest["tasks"]}
    assert ids == {"mbpp_sanitized:605", "mbpp_sanitized:256", "mbpp_sanitized:14", "mbpp_sanitized:163", "mbpp_sanitized:458"}
    assert all(t["algorithm_family"] == "scalar_numeric_or_geometry" for t in manifest["tasks"])
