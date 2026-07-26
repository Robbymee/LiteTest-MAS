from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WHEEL_DIR = ROOT / "release" / "private" / "m11_codec_wheels"


def main() -> int:
    return subprocess.run(
        [sys.executable, "-m", "pip", "install", "--no-index", "--find-links", str(WHEEL_DIR), "-r", str(ROOT / "requirements" / "m11-codec-lock.txt")],
        cwd=ROOT,
    ).returncode


if __name__ == "__main__":
    raise SystemExit(main())
