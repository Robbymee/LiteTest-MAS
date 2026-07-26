from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

def audit_trace(trace: dict) -> dict[str, object]:
    per_role = trace.get("per_role_request_count", {})
    errors = []
    for role in ("Planner", "Solver", "Critic"):
        if per_role.get(role, 0) < 1:
            errors.append(f"{role}_missing_independent_request")
    if trace.get("llm_backed_agent_count", 0) < 3:
        errors.append("llm_backed_agent_count_lt_3")
    return {"valid": not errors, "errors": errors, "metrics": trace}


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--trace", type=Path, required=True)
    args = parser.parse_args()
    result = audit_trace(json.loads(args.trace.read_text(encoding="utf-8")))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
