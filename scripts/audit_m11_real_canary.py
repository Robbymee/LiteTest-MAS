from __future__ import annotations

import json
from pathlib import Path


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    args = parser.parse_args()
    result = {"valid": False, "executed": False, "reason": "real canary requires M11 freeze; freeze not created"}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
