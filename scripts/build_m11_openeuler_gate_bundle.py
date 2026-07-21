from __future__ import annotations

import hashlib
import io
import json
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "release" / "private"
STAGE_NAME = "m11_openeuler_gate_bundle_v4"
ARCHIVE = OUT_DIR / f"{STAGE_NAME}_20260720.tar.gz"


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    tree = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=ROOT, text=True).strip()
    with tempfile.TemporaryDirectory(prefix="m11-v4-") as td:
        parent = Path(td)
        bundle = parent / STAGE_NAME
        bundle.mkdir()
        # A complete tracked snapshot, independent of .git on the target.
        archive_bytes = subprocess.check_output(
            ["git", "archive", "--format=tar", "--prefix=source/", commit], cwd=ROOT
        )
        with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:") as tf:
            tf.extractall(bundle)
        expected_raw = subprocess.check_output(
            ["git", "-c", "core.quotepath=false", "ls-tree", "-r", "-z", "--name-only", commit],
            cwd=ROOT,
        )
        expected = [p.decode("utf-8") for p in expected_raw.split(b"\0") if p]
        write(bundle / "source_tracked_files.txt", "\n".join(expected) + "\n")
        source_files = sorted(
            p.relative_to(bundle / "source").as_posix()
            for p in (bundle / "source").rglob("*") if p.is_file()
        )
        if sorted(expected) != source_files:
            missing = sorted(set(expected) - set(source_files))
            raise RuntimeError(f"source snapshot mismatch; missing={missing[:5]}")
        write(bundle / "source_checksums.sha256",
              "\n".join(f"{digest(bundle/'source'/rel)}  {rel}" for rel in source_files) + "\n")
        extra_files = []
        for rel in [
            "datasets/processed/mbpp/mbpp_tasks.jsonl",
            "datasets/processed/mbpp/import_errors.json",
            "datasets/processed/mbpp/import_summary.json",
            "datasets/processed/humaneval_plus/humaneval_plus_tasks.jsonl",
            "datasets/processed/humaneval_plus/import_errors.json",
            "datasets/processed/humaneval_plus/metadata.json",
        ]:
            src = ROOT / rel
            if src.exists():
                dst = bundle / "source" / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                extra_files.append({"path": rel, "sha256": digest(dst), "bytes": dst.stat().st_size, "reason": "offline_full_suite_dataset"})
        write(bundle / "source_extra_files.json", json.dumps(extra_files, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
        write(bundle / "SOURCE_COMMIT", commit + "\n")
        write(bundle / "SOURCE_TREE", tree + "\n")
        req = "cbor2==5.6.5\npytest==9.0.3\n"
        write(bundle / "requirements/m11-openeuler-lock.txt", req)
        write(bundle / "requirements/m11-openeuler-environment.txt",
              "OS=openEuler 24.03-LTS-SP3\nPython=3.11\narchitecture=x86_64\n")
        wheel_src = ROOT / "release/private/m11_v2_wheels_tmp2"
        if not wheel_src.exists():
            wheel_src = Path("H:/OA/LiteTest-MAS/release/private/m11_v2_wheels_tmp2")
        if not wheel_src.exists():
            raise SystemExit("Linux wheelhouse missing; run pip download first")
        shutil.copytree(wheel_src, bundle / "wheels")
        wheel_manifest = ROOT / "third_party_manifests/m11_openeuler_wheels_v2.json"
        if wheel_manifest.exists():
            shutil.copy2(wheel_manifest, bundle / "wheels/MANIFEST.json")
        (bundle / "golden_inputs").mkdir()
        golden = ROOT / "experiments/m11/codec_golden_vectors.json"
        if golden.exists():
            shutil.copy2(golden, bundle / "golden_inputs/codec_golden_vectors.json")
        (bundle / "gate_scripts").mkdir()
        for rel in ["scripts/audit_m11_codec_installation.py", "scripts/audit_m11_socket_transport.py",
                    "scripts/audit_m11_memory_policy.py", "scripts/audit_m11_sandbox.py",
                    "scripts/run_m11_stage2_5_windows_gate.py",
                    "scripts/run_m11_openeuler_v4_evidence.py"]:
            src = ROOT / rel
            if src.exists():
                shutil.copy2(src, bundle / "gate_scripts" / src.name)
        (bundle / "output").mkdir()
        run = r'''#!/usr/bin/env bash
set -Eeuo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd -P)"
BUNDLE_ROOT="$SCRIPT_DIR"; SOURCE_ROOT="$BUNDLE_ROOT/source"; OUTPUT_ROOT="$BUNDLE_ROOT/output"
cd "$BUNDLE_ROOT"
PYTHON_BIN="${PYTHON_BIN:-$(command -v python3 || true)}"
RC=0
finalize_results() {
  local code="${1:-1}"
  mkdir -p "$OUTPUT_ROOT"
  printf '%s\n' "$code" > "$OUTPUT_ROOT/exit_code.txt"
  if [ "$code" -ne 0 ] && [ ! -f "$OUTPUT_ROOT/preflight.json" ]; then
    printf '{"valid":false,"exit_code":%s,"blocker":"gate_failed_before_preflight"}\n' "$code" > "$OUTPUT_ROOT/preflight.json"
  fi
  tar -czf "$BUNDLE_ROOT/m11_openeuler_gate_results_v4_20260720.tar.gz" -C "$BUNDLE_ROOT" output evidence MANIFEST.json SOURCE_COMMIT SOURCE_TREE CHECKSUMS.sha256 source_extra_files.json
}
trap 'rc=$?; trap - EXIT; finalize_results "$rc"; exit "$rc"' EXIT
[ -n "$PYTHON_BIN" ] || { echo '{"valid":false,"blocker":"python3_not_found"}' > "$OUTPUT_ROOT/preflight.json"; exit 127; }
"$PYTHON_BIN" --version | tee "$OUTPUT_ROOT/python.txt"
"$PYTHON_BIN" -m pip --version | tee "$OUTPUT_ROOT/pip.txt"
export PYTHONPATH="$BUNDLE_ROOT/.runtime_site:$SOURCE_ROOT${PYTHONPATH:+:$PYTHONPATH}"
mkdir -p "$BUNDLE_ROOT/.runtime_site"
"$PYTHON_BIN" -m pip install --no-index --find-links "$BUNDLE_ROOT/wheels" --target "$BUNDLE_ROOT/.runtime_site" -r "$BUNDLE_ROOT/requirements/m11-openeuler-lock.txt"
"$PYTHON_BIN" -c "import cbor2,pytest; print('cbor2',getattr(cbor2,'__version__','5.6.5')); print('pytest',pytest.__version__)" | tee "$OUTPUT_ROOT/dependencies.txt"
"$PYTHON_BIN" -c "import json,platform,sys; print(json.dumps({'os':platform.system(),'release':platform.release(),'machine':platform.machine(),'python':sys.version}, indent=2))" > "$OUTPUT_ROOT/os_manifest.json"
if [ ! -d "$SOURCE_ROOT/tests/m11" ] || ! find "$SOURCE_ROOT/tests/m11" -name 'test_*.py' -print -quit | grep -q .; then
  printf '{"valid":false,"exit_code":4,"blocker":"missing_tests_m11"}\n' > "$OUTPUT_ROOT/preflight.json"
  exit 4
fi
set +e
"$PYTHON_BIN" -m pytest --collect-only -q "$SOURCE_ROOT/tests/m11" > "$OUTPUT_ROOT/collect_m11.txt" 2>&1
COLLECT_RC=$?
set -e
if [ "$COLLECT_RC" -ne 0 ]; then
  printf '{"valid":false,"exit_code":%s,"blocker":"pytest_collect_only_failed"}\n' "$COLLECT_RC" > "$OUTPUT_ROOT/preflight.json"
  exit "$COLLECT_RC"
fi
COLLECT_COUNT=$(grep -Eo '[0-9]+ tests? collected' "$OUTPUT_ROOT/collect_m11.txt" | awk '{print $1}' | tail -n 1)
if [ -z "$COLLECT_COUNT" ] || [ "$COLLECT_COUNT" -le 0 ]; then
  printf '{"valid":false,"exit_code":4,"blocker":"pytest_collect_count_zero"}\n' > "$OUTPUT_ROOT/preflight.json"
  exit 4
fi
set +e
"$PYTHON_BIN" -m pytest --collect-only -q "$SOURCE_ROOT/tests" > "$OUTPUT_ROOT/collect_all.txt" 2>&1
COLLECT_ALL_RC=$?
set -e
if [ "$COLLECT_ALL_RC" -ne 0 ]; then
  printf '{"valid":false,"exit_code":%s,"blocker":"pytest_collect_all_failed"}\n' "$COLLECT_ALL_RC" > "$OUTPUT_ROOT/preflight.json"
  exit "$COLLECT_ALL_RC"
fi
if [ ! -f "$SOURCE_ROOT/datasets/processed/mbpp/mbpp_tasks.jsonl" ] || [ ! -f "$SOURCE_ROOT/datasets/processed/humaneval_plus/humaneval_plus_tasks.jsonl" ]; then
  printf '{"valid":false,"exit_code":4,"blocker":"processed_dataset_missing"}\n' > "$OUTPUT_ROOT/preflight.json"
  exit 4
fi
printf '{"valid":true,"source_commit":"%s","source_tree":"%s","collected_m11":%s,"collect_all_success":true,"processed_dataset_present":true}\n' "$(tr -d '\n' < SOURCE_COMMIT)" "$(tr -d '\n' < SOURCE_TREE)" "$COLLECT_COUNT" > "$OUTPUT_ROOT/preflight.json"
cd "$SOURCE_ROOT"
"$PYTHON_BIN" scripts/run_m11_openeuler_v4_evidence.py "$BUNDLE_ROOT/evidence" | tee "$OUTPUT_ROOT/evidence_runner.txt"
cd "$SOURCE_ROOT"
"$PYTHON_BIN" -m pytest tests/m11 -q | tee "$OUTPUT_ROOT/pytest_m11.txt"
"$PYTHON_BIN" -m pytest tests -q | tee "$OUTPUT_ROOT/pytest_all.txt"
'''
        write(bundle / "run_openeuler_gate.sh", run)
        (bundle / "run_openeuler_gate.sh").chmod(0o755)
        write(bundle / "README.md", f"# M11 openEuler V4 Offline Gate\n\nSOURCE_COMMIT={commit}\n")
        manifest = {"bundle_name": STAGE_NAME, "source_commit": commit, "source_tree": tree,
                    "expected_tracked_count": len(expected), "actual_source_count": len(source_files), "extra_source_files": extra_files,
                    "codec": {"name": "canonical_cbor", "library": "cbor2", "version": "5.6.5"},
                    "python_entrypoint": "python3", "top_level": STAGE_NAME}
        write(bundle / "MANIFEST.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        lines = []
        for p in sorted(x for x in bundle.rglob("*") if x.is_file() and x.name != "CHECKSUMS.sha256"):
            lines.append(f"{digest(p)}  {p.relative_to(bundle).as_posix()}")
        write(bundle / "CHECKSUMS.sha256", "\n".join(lines) + "\n")
        if ARCHIVE.exists():
            ARCHIVE.unlink()
        with tarfile.open(ARCHIVE, "w:gz") as tf:
            tf.add(bundle, arcname=STAGE_NAME)
    print(json.dumps({"archive": str(ARCHIVE), "sha256": digest(ARCHIVE),
                      "source_commit": commit, "source_tree": tree}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
