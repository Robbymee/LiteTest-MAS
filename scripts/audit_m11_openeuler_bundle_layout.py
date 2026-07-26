from __future__ import annotations
import json, tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "release/private/m11_openeuler_gate_bundle_v2_20260720.tar.gz"

def main() -> int:
    with tarfile.open(ARCHIVE, "r:gz") as tf:
        names = [n for n in tf.getnames() if n]
    top = sorted({n.split("/", 1)[0] for n in names})
    bad = [n for n in names if n.startswith("/") or ".." in Path(n).parts]
    result = {"top_level": top, "unique_top_level": top == ["m11_openeuler_gate_bundle_v2"],
              "file_count": len(names), "unsafe_paths": bad, "valid": not bad and top == ["m11_openeuler_gate_bundle_v2"]}
    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
