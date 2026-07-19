from __future__ import annotations

import json
from pathlib import Path


def main() -> int:
    policy = json.loads(Path("experiments/m11/memory_policy.json").read_text(encoding="utf-8"))
    required = ["confidence_threshold", "top_k", "future_task_visibility_policy", "public_evidence_policy"]
    errors = [key for key in required if key not in policy]
    valid = not errors and policy["future_task_visibility_policy"] == "writer_cannot_read_future_task_description"
    print(json.dumps({"valid": valid, "errors": errors, "memory_policy_version": policy.get("memory_policy_version"), "frozen": policy.get("frozen")}, ensure_ascii=False, indent=2))
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
