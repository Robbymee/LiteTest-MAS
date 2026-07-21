from __future__ import annotations

import hashlib
import json
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "release/private/m11_openeuler_gate_bundle_v4_20260720.tar.gz"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def main() -> int:
    errors = []
    with tarfile.open(ARCHIVE, "r:gz") as tf:
        names = tf.getnames()
        top = {n.split("/", 1)[0] for n in names if n}
        if top != {"m11_openeuler_gate_bundle_v4"}:
            errors.append(f"top_level={sorted(top)}")
        for m in tf.getmembers():
            if m.name.startswith("/") or ".." in Path(m.name).parts or m.issym() or m.islnk():
                errors.append(f"unsafe:{m.name}")
            if "win_amd64" in m.name or "win32" in m.name or "macosx" in m.name:
                errors.append(f"non_linux_wheel:{m.name}")
    with tarfile.open(ARCHIVE, "r:gz") as tf:
        tf.extractall(ROOT / "release/private/m11_v4_verify_tmp")
    bundle = ROOT / "release/private/m11_v4_verify_tmp/m11_openeuler_gate_bundle_v4"
    required = ["run_openeuler_gate.sh", "MANIFEST.json", "CHECKSUMS.sha256", "SOURCE_COMMIT", "SOURCE_TREE",
                "source", "source_tracked_files.txt", "source_checksums.sha256",
                "wheels", "requirements/m11-openeuler-lock.txt", "source_extra_files.json"]
    for rel in required:
        if not (bundle / rel).exists():
            errors.append(f"missing:{rel}")
    if bundle.exists():
        for line in (bundle / "CHECKSUMS.sha256").read_text(encoding="utf-8").splitlines():
            expected, rel = line.split("  ", 1)
            if sha(bundle / rel) != expected:
                errors.append(f"checksum:{rel}")
        text = (bundle / "run_openeuler_gate.sh").read_text(encoding="utf-8")
        if "\npython " in text or "\npip " in text:
            errors.append("bare_python_or_pip")
        if not (bundle / "source/tests/m11").is_dir():
            errors.append("missing:source/tests/m11")
        if not list((bundle / "source/tests/m11").glob("test_*.py")):
            errors.append("empty:source/tests/m11")
        for rel in ["source/datasets/processed/mbpp/mbpp_tasks.jsonl", "source/datasets/processed/humaneval_plus/humaneval_plus_tasks.jsonl", "source/scripts/run_m11_openeuler_v4_evidence.py"]:
            if not (bundle / rel).exists():
                errors.append(f"missing:{rel}")
    print(json.dumps({"valid": not errors, "errors": errors}, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
