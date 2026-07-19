from __future__ import annotations

import json
from pathlib import Path


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.manifest.read_text(encoding="utf-8"))
    request_ids = [row["request_id"] for row in data]
    valid = len(request_ids) == len(set(request_ids))
    print(json.dumps({"valid": valid, "request_count": len(request_ids), "unique_request_count": len(set(request_ids))}, ensure_ascii=False, indent=2))
    return 0 if valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
