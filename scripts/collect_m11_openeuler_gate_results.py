from __future__ import annotations

import json
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULT = ROOT / "m11_openeuler_gate_results_20260720.tar.gz"
OUT = ROOT / "runs" / "m11" / "stage2_5_openeuler_offline_gate_20260720_collected"


def main() -> int:
    if not RESULT.exists():
        print(json.dumps({"valid": False, "reason": "result_tar_missing"}, indent=2))
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    with tarfile.open(RESULT, "r:gz") as tf:
        tf.extractall(OUT)
    print(json.dumps({"valid": True, "collected_to": str(OUT)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
