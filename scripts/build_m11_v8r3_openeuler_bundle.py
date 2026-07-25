"""Build a portable, offline V8R3R2 openEuler execution bundle."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.build_m11_portable_git_context import build_context

# R3R3 is an evidence-only rerun of the unchanged V8R3 freeze after fixing a
# platform-release false positive in the public-evidence scanner.  It must not
# overwrite the invalid R3R2 result or be labelled as that result.
STAGE = "m11_openeuler_v8r3r3_bundle_20260725"
LOCK = ("cbor2==5.6.5", "pytest==9.0.3")
REQUIRED_WHEELS = {
    "cbor2-5.6.5-cp311-cp311-manylinux_2_17_x86_64.manylinux2014_x86_64.whl",
    "pytest-9.0.3-py3-none-any.whl", "pluggy-1.6.0-py3-none-any.whl",
    "iniconfig-2.3.0-py3-none-any.whl", "packaging-26.2-py3-none-any.whl",
    "pygments-2.20.0-py3-none-any.whl", "colorama-0.4.6-py2.py3-none-any.whl",
}


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def git(args: list[str]) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def audit_wheelhouse(source: Path) -> list[dict[str, Any]]:
    wheels = sorted(source.glob("*.whl"))
    names = {path.name for path in wheels}
    if names != REQUIRED_WHEELS:
        raise ValueError("wheelhouse filenames do not match the frozen V8R3 lock closure")
    result: list[dict[str, Any]] = []
    for path in wheels:
        try:
            with zipfile.ZipFile(path) as archive:
                metadata = next(name for name in archive.namelist() if name.endswith(".dist-info/METADATA"))
                text = archive.read(metadata).decode("utf-8")
        except (OSError, zipfile.BadZipFile, StopIteration, UnicodeDecodeError) as exc:
            raise ValueError(f"invalid wheel: {path.name}") from exc
        fields = dict(line.split(": ", 1) for line in text.splitlines() if ": " in line and line.split(": ", 1)[0] in {"Name", "Version"})
        if "Name" not in fields or "Version" not in fields:
            raise ValueError(f"wheel metadata missing name/version: {path.name}")
        result.append({"filename": path.name, "size": path.stat().st_size, "sha256": digest(path), "name": fields["Name"], "version": fields["Version"], "metadata_valid": True})
    return result


def runner_script() -> str:
    return f'''#!/usr/bin/env bash
set -Eeuo pipefail
BUNDLE_ROOT="$(cd -- "$(dirname -- "${{BASH_SOURCE[0]}}")" >/dev/null 2>&1 && pwd -P)"
SOURCE_ROOT="$BUNDLE_ROOT/source"
SITE_ROOT="$BUNDLE_ROOT/.runtime_site"
OUT="$BUNDLE_ROOT/output/stage2_5_v8r3r3_openeuler_formal_20260725"
RESULT="$BUNDLE_ROOT/m11_openeuler_v8r3r3_results_20260725.tar.gz"
PYTHON_BIN="${{PYTHON_BIN:-$(command -v python3 || true)}}"
[ -n "$PYTHON_BIN" ] || {{ echo 'python3 not found' >&2; exit 127; }}
[ -n "${{M11_V8R2_LLM_BASE_URL:-}}" ] || {{ echo 'M11_V8R2_LLM_BASE_URL is required' >&2; exit 2; }}
[ ! -e "$OUT" ] || {{ echo 'refusing to overwrite result directory' >&2; exit 3; }}
mkdir -p "$SITE_ROOT"
"$PYTHON_BIN" -m pip install --no-index --find-links "$BUNDLE_ROOT/wheels" --target "$SITE_ROOT" -r "$BUNDLE_ROOT/requirements/m11-v8r3-openeuler-lock.txt"
export PYTHONPATH="$SITE_ROOT:$SOURCE_ROOT${{PYTHONPATH:+:$PYTHONPATH}}"
export M11_V8R2_LLM_BASE_URL
"$PYTHON_BIN" - <<'PY'
import platform, sys
assert sys.version_info[:2] == (3, 11), sys.version
assert platform.machine().lower() in {{'x86_64', 'amd64'}}, platform.machine()
import cbor2, pytest
assert getattr(cbor2, '__version__', '5.6.5') == '5.6.5'
assert pytest.__version__ == '9.0.3'
PY
"$PYTHON_BIN" "$SOURCE_ROOT/scripts/run_m11_v8r3_formal.py" --platform-label openeuler --output "$OUT"
"$PYTHON_BIN" "$SOURCE_ROOT/scripts/verify_m11_v8r3_formal.py" "$OUT"
tar -C "$BUNDLE_ROOT/output" -czf "$RESULT" "$(basename "$OUT")"
sha256sum "$RESULT" > "$RESULT.sha256"
'''


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--wheelhouse", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "release/private" / f"{STAGE}.tar.gz")
    args = parser.parse_args()
    if git(["status", "--short", "--untracked-files=no"]):
        raise RuntimeError("tracked source worktree must be clean before bundle build")
    wheel_manifest = audit_wheelhouse(args.wheelhouse)
    commit, tree = git(["rev-parse", "HEAD"]), git(["rev-parse", "HEAD^{tree}"])
    with tempfile.TemporaryDirectory(prefix="m11-v8r3-bundle-") as raw:
        parent = Path(raw); bundle = parent / STAGE; bundle.mkdir()
        context = build_context(ROOT, bundle / "source", branch_name=git(["branch", "--show-current"]))
        shutil.copytree(args.wheelhouse, bundle / "wheels")
        write(bundle / "requirements/m11-v8r3-openeuler-lock.txt", "\n".join(LOCK) + "\n")
        write(bundle / "requirements/platform.txt", "OS=openEuler 24.03-LTS-SP3\nPython=3.11\nArchitecture=x86_64\n")
        write(bundle / "run_v8r3r2_openeuler.sh", runner_script()); (bundle / "run_v8r3r2_openeuler.sh").chmod(0o755)
        write(bundle / "WHEELHOUSE_MANIFEST.json", json.dumps({"schema": "m11.v8r3.wheelhouse.v1", "platform": "manylinux_2_17_x86_64", "python_abi": "cp311", "wheels": wheel_manifest}, indent=2, sort_keys=True) + "\n")
        manifest = {"schema": "m11.v8r3.bundle.v1", "stage": STAGE, "source_commit": commit, "source_tree": tree, "portable_git_context": context, "wheelhouse_manifest_sha256": digest(bundle / "WHEELHOUSE_MANIFEST.json"), "provider_topology": "windows_hosted_provider_remote_client", "result_filename": "m11_openeuler_v8r3r3_results_20260725.tar.gz", "stage3_started": False, "freeze_created": False, "real_canary_started": False, "ten_task_experiment_started": False, "push_merge_tag_status": "none"}
        write(bundle / "MANIFEST.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        checksums = [f"{digest(path)}  {path.relative_to(bundle).as_posix()}" for path in sorted(bundle.rglob("*")) if path.is_file() and path.name != "CHECKSUMS.sha256"]
        write(bundle / "CHECKSUMS.sha256", "\n".join(checksums) + "\n")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tarfile.open(args.output, "w:gz", format=tarfile.PAX_FORMAT) as archive:
            archive.add(bundle, arcname=STAGE, recursive=True)
    print(json.dumps({"archive": str(args.output), "size": args.output.stat().st_size, "sha256": digest(args.output), "source_commit": commit, "source_tree": tree, "wheel_count": len(wheel_manifest)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
