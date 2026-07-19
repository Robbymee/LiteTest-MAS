from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "release" / "private" / "m11_openeuler_gate_bundle"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def main() -> int:
    checks = BUNDLE / "checksums.txt"
    if not checks.exists():
        print("missing checksums.txt")
        return 1
    ok = True
    for line in checks.read_text(encoding="utf-8").splitlines():
        expected, rel = line.split("  ", 1)
        actual = sha256(BUNDLE / rel)
        if actual != expected:
            print(f"mismatch {rel}")
            ok = False
    print("valid=true" if ok else "valid=false")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
