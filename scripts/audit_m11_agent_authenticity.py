from __future__ import annotations

import ast
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def find_backend_generate_calls() -> list[dict[str, object]]:
    calls: list[dict[str, object]] = []
    for path in [ROOT / "experiments/m10_runner.py", ROOT / "experiments/m9_1_runner.py", ROOT / "runtime/real_llm_runner.py"]:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "generate":
                calls.append({"file": path.relative_to(ROOT).as_posix(), "line": node.lineno, "role_inferred": "Solver/TestGen candidate generation" if "m10_runner" in path.name else "single backend call"})
    return calls


def main() -> int:
    calls = find_backend_generate_calls()
    result = {
        "current_system": "m10_rc",
        "formal_task_backend_generate_sites": [c for c in calls if c["file"] == "experiments/m10_runner.py"],
        "conclusion": {
            "provider_request_per_m10_task": 1,
            "llm_backed_roles": ["Executor/Solver prompt caller"],
            "logical_only_roles": ["Planner", "Retriever", "Summarizer"],
            "transport": "in_process_serialization_and_accounting",
            "testgen_actual_test_generation": False,
            "memory_source": "fixed public summary selected by runner",
        },
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
