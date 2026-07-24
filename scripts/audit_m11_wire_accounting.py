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
    # Every socket write is represented by one receipt.  The actual write
    # already includes the frame header and payload, so ACK/retry metadata is
    # explanatory only and must never be added a second time.
    writes = [int(r.get("actual_bytes_written") or r["total_bytes_written"]) for r in receipts]
    total = sum(writes)
    result = {
        "valid": all(value >= 0 for value in writes),
        "protocol_total_bytes": total,
        "receipt_count": len(receipts),
        "accounting_definition": "sum(unique actual_bytes_written per socket write; receiver bytes are reconciliation only)",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
