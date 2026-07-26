from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    graph = json.loads((ROOT / "experiments" / "m11" / "task_relation_graph.json").read_text(encoding="utf-8"))
    metrics = graph["metrics"]
    result = {
        "valid": bool(metrics["negative_control_separation_valid"]),
        "negative_control_max_relation": metrics["negative_control_max_relation"],
        "negative_algorithm_tag_overlap": metrics["negative_algorithm_tag_overlap"],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
