from __future__ import annotations

import json
from pathlib import Path


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--checks", type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.checks.read_text(encoding="utf-8"))
    checks = data.get("checks", [])
    valid = all(item.get("sender_actual_bytes_written") == item.get("receiver_actual_bytes_read") for item in checks)
    print(json.dumps({"valid": valid, "checked_messages": len(checks)}, ensure_ascii=False, indent=2))
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
