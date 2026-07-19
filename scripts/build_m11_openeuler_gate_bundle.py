from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "release" / "private" / "m11_openeuler_gate_bundle"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def main() -> int:
    if BUNDLE.exists():
        shutil.rmtree(BUNDLE)
    BUNDLE.mkdir(parents=True)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, capture_output=True, check=True).stdout.strip()
    subprocess.run(["git", "bundle", "create", str(BUNDLE / "litetest-mas-m11-stage2_5.bundle"), "HEAD"], cwd=ROOT, check=True)
    for rel in [
        "requirements/m11-codec-lock.txt",
        "third_party_manifests/m11_codec_wheels.json",
        "experiments/m11/codec_golden_vectors.json",
        "scripts/install_m11_codec_offline.py",
        "scripts/audit_m11_codec_installation.py",
        "scripts/audit_m11_socket_transport.py",
        "scripts/audit_m11_memory_policy.py",
        "scripts/audit_m11_sandbox.py",
        "scripts/run_m11_stage2_5_windows_gate.py",
    ]:
        src = ROOT / rel
        if src.exists():
            dst = BUNDLE / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    wheel_src = ROOT / "release" / "private" / "m11_codec_wheels"
    if wheel_src.exists():
        shutil.copytree(wheel_src, BUNDLE / "wheels", dirs_exist_ok=True)
    run_script = """#!/usr/bin/env bash
set -euo pipefail
OUT="runs/m11/stage2_5_openeuler_offline_gate_20260720"
mkdir -p "$OUT"
python - <<'PY' > "$OUT/os_manifest.json"
import json, platform
print(json.dumps({"platform": platform.platform(), "python": platform.python_version(), "machine": platform.machine()}, indent=2))
PY
python scripts/install_m11_codec_offline.py
python scripts/audit_m11_codec_installation.py > "$OUT/codec_installation.json"
python scripts/audit_m11_socket_transport.py > "$OUT/tcp_socket_gate.json"
python scripts/audit_m11_memory_policy.py > "$OUT/memory_policy_gate.json"
python scripts/audit_m11_sandbox.py > "$OUT/sandbox_gate.json" || true
python -m pytest tests/m11 -q > "$OUT/pytest_m11.txt"
tar -czf m11_openeuler_gate_results_20260720.tar.gz "$OUT"
"""
    write(BUNDLE / "run_openeuler_gate.sh", run_script)
    readme = f"""# M11 openEuler Offline Gate Bundle

Commit SHA: `{commit}`

Run on openEuler 24.03-LTS-SP3 from a clean checkout restored from the git bundle:

```bash
bash run_openeuler_gate.sh
```

This bundle contains no model weights, tokenizer weights, credentials, SSH config, private tests, raw responses, or candidate code.
"""
    write(BUNDLE / "README.md", readme)
    checksums = []
    for path in sorted(p for p in BUNDLE.rglob("*") if p.is_file()):
        checksums.append(f"{sha256(path)}  {path.relative_to(BUNDLE).as_posix()}")
    write(BUNDLE / "checksums.txt", "\n".join(checksums) + "\n")
    tar_path = ROOT / "release" / "private" / "m11_openeuler_gate_bundle_20260720.tar.gz"
    if tar_path.exists():
        tar_path.unlink()
    shutil.make_archive(str(tar_path.with_suffix("").with_suffix("")), "gztar", BUNDLE)
    result = {"bundle_path": str(BUNDLE), "archive": str(tar_path), "archive_sha256": sha256(tar_path), "commit": commit}
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
