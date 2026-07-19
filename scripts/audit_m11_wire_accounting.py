from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--receipts", type=Path, required=True)
    args = parser.parse_args()
    receipts = json.loads(args.receipts.read_text(encoding="utf-8"))
    total = sum(int(r["total_bytes_written"]) + int(r.get("ack_bytes", 0)) + int(r.get("retry_bytes", 0)) for r in receipts)
    result = {"valid": True, "protocol_total_bytes": total, "receipt_count": len(receipts)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
