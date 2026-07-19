from __future__ import annotations

import json
from pathlib import Path


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.manifest.read_text(encoding="utf-8"))
    pids = {row["role"]: row["pid"] for row in data}
    valid = len(set(pids.values())) >= 3
    print(json.dumps({"valid": valid, "unique_pid_count": len(set(pids.values())), "pids": pids}, ensure_ascii=False, indent=2))
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
