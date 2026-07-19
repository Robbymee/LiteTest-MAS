from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "release" / "private" / "m11_codec_wheels"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "pip", "download", "-r", str(ROOT / "requirements" / "m11-codec-lock.txt"), "-d", str(OUT), "--only-binary=:all:"]
    proc = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=False)
    wheels = []
    for path in sorted(OUT.glob("*.whl")):
        wheels.append({"filename": path.name, "sha256": sha256(path), "bytes": path.stat().st_size})
    manifest = {
        "schema_version": "m11.codec_wheels.1",
        "selected_codec": "canonical_cbor",
        "package": "cbor2",
        "version": "5.6.5",
        "download_returncode": proc.returncode,
        "wheels": wheels,
        "openeuler_verified": False,
        "notes": "Bundle is prepared locally. openEuler must install and verify independently.",
    }
    (ROOT / "third_party_manifests").mkdir(exist_ok=True)
    (ROOT / "third_party_manifests" / "m11_codec_wheels.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if wheels else 1


if __name__ == "__main__":
    raise SystemExit(main())
