from __future__ import annotations

import hashlib
import json
import argparse
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_m11_portable_git_context import PROTECTED_REVISIONS, PROTECTED_TAGS, build_context
from scripts.materialize_m11_processed_test_dataset import materialize
OUT_DIR = ROOT / "release" / "private"
STAGE_NAME = "m11_openeuler_gate_bundle_v7"
ARCHIVE = OUT_DIR / f"{STAGE_NAME}_20260722.tar.gz"
BUILD_DIR = ROOT / "runs" / "m11" / "stage2_5_openeuler_v7_build_20260722"
DATASET_MANIFEST = ROOT / "datasets/manifests/processed_test_dataset_v7.json"
V5_TCP_EVIDENCE = Path(
    "H:/OA/LiteTest-MAS-worktrees/m11-stage3-freeze-20260721/runs/m11/stage3_ingestion_20260721/v5_result_extracted/evidence/tcp.json"
)
FOUR_NODES = [
    "tests/test_competition_delivery_audit.py::test_repository_audit_reports_real_gaps_and_preserves_protected_revisions",
    "tests/test_competition_delivery_audit.py::test_audit_cli_supports_incomplete_acceptance",
    "tests/test_m9_p3.py::test_mock_canary_cli_and_public_verifier",
    "tests/test_m9_p3.py::test_g4_mock_canary_uses_state_and_memory",
]


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def git(args: list[str]) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def materialize_extra_datasets(source: Path, dataset_bundle: Path, expected_sha256: str) -> list[dict[str, object]]:
    receipt = materialize(
        dataset_bundle,
        expected_sha256,
        DATASET_MANIFEST,
        source,
        BUILD_DIR / "bundle_dataset_materialization_receipt.json",
    )
    return [
        {
            "path": item["relative_path"],
            "sha256": item["sha256"],
            "bytes": item["size"],
            "reason": "verified_offline_full_suite_dataset",
        }
        for item in receipt["materialized_files"]
    ]


def run_script_text() -> str:
    nodes = " ".join(f'"{node}"' for node in FOUR_NODES)
    protected = " ".join(f"{name}:{rev}" for name, rev in PROTECTED_REVISIONS.items())
    tags = " ".join(f"{name}:{tag}" for name, tag in PROTECTED_TAGS.items())
    return f'''#!/usr/bin/env bash
set -Eeuo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${{BASH_SOURCE[0]}}")" >/dev/null 2>&1 && pwd -P)"
BUNDLE_ROOT="$SCRIPT_DIR"; SOURCE_ROOT="$BUNDLE_ROOT/source"; OUTPUT_ROOT="$BUNDLE_ROOT/output"; EVIDENCE_ROOT="$BUNDLE_ROOT/evidence"
cd "$BUNDLE_ROOT"
PYTHON_BIN="${{PYTHON_BIN:-$(command -v python3 || true)}}"
RC=0
finalize_results() {{
  local code="${{1:-1}}"
  mkdir -p "$OUTPUT_ROOT" "$EVIDENCE_ROOT"
  printf '%s\\n' "$code" > "$OUTPUT_ROOT/exit_code.txt"
  if [ "$code" -ne 0 ] && [ ! -f "$OUTPUT_ROOT/preflight.json" ]; then
    printf '{{"valid":false,"exit_code":%s,"blocker":"gate_failed_before_preflight"}}\\n' "$code" > "$OUTPUT_ROOT/preflight.json"
  fi
  tar -czf "$BUNDLE_ROOT/m11_openeuler_gate_results_v7_20260722.tar.gz" -C "$BUNDLE_ROOT" output evidence MANIFEST.json SOURCE_COMMIT SOURCE_TREE CHECKSUMS.sha256 source_extra_files.json negative_inputs
}}
trap 'rc=$?; trap - EXIT; finalize_results "$rc"; exit "$rc"' EXIT
[ -n "$PYTHON_BIN" ] || {{ echo '{{"valid":false,"blocker":"python3_not_found"}}' > "$OUTPUT_ROOT/preflight.json"; exit 127; }}
mkdir -p "$OUTPUT_ROOT" "$EVIDENCE_ROOT" "$BUNDLE_ROOT/.runtime_site"
"$PYTHON_BIN" --version | tee "$OUTPUT_ROOT/python.txt"
git --version | tee "$OUTPUT_ROOT/git_version.txt"
"$PYTHON_BIN" -m pip --version | tee "$OUTPUT_ROOT/pip.txt"
export PYTHONPATH="$BUNDLE_ROOT/.runtime_site:$SOURCE_ROOT${{PYTHONPATH:+:$PYTHONPATH}}"
"$PYTHON_BIN" -m pip install --no-index --find-links "$BUNDLE_ROOT/wheels" --target "$BUNDLE_ROOT/.runtime_site" -r "$BUNDLE_ROOT/requirements/m11-openeuler-lock.txt"
"$PYTHON_BIN" -c "import cbor2,pytest; print('cbor2',getattr(cbor2,'__version__','5.6.5')); print('pytest',pytest.__version__)" | tee "$OUTPUT_ROOT/dependencies.txt"
"$PYTHON_BIN" -c "import json,platform,sys; print(json.dumps({{'os':platform.system(),'release':platform.release(),'machine':platform.machine(),'python':sys.version}}, indent=2))" > "$OUTPUT_ROOT/os_manifest.json"
cd "$SOURCE_ROOT"
HEAD_EXPECTED="$(tr -d '\\n' < "$BUNDLE_ROOT/SOURCE_COMMIT")"
TREE_EXPECTED="$(tr -d '\\n' < "$BUNDLE_ROOT/SOURCE_TREE")"
GIT_ERRORS=()
[ -d .git ] || GIT_ERRORS+=("missing_git_dir")
[ "$(git rev-parse --is-inside-work-tree)" = "true" ] || GIT_ERRORS+=("not_inside_worktree")
[ "$(git rev-parse --show-toplevel)" = "$SOURCE_ROOT" ] || GIT_ERRORS+=("toplevel_mismatch")
[ "$(git rev-parse HEAD)" = "$HEAD_EXPECTED" ] || GIT_ERRORS+=("head_mismatch")
[ "$(git rev-parse 'HEAD^{{tree}}')" = "$TREE_EXPECTED" ] || GIT_ERRORS+=("tree_mismatch")
[ -z "$(git status --porcelain)" ] || GIT_ERRORS+=("status_not_clean")
TRACKED_COUNT="$(git ls-files | wc -l | tr -d ' ')"
MANIFEST_TRACKED="$("$PYTHON_BIN" -c "import json; print(json.load(open('$BUNDLE_ROOT/MANIFEST.json', encoding='utf-8'))['portable_git_context']['tracked_file_count'])")"
[ "$TRACKED_COUNT" = "$MANIFEST_TRACKED" ] || GIT_ERRORS+=("tracked_count_mismatch")
for item in {protected}; do name="${{item%%:*}}"; rev="${{item#*:}}"; git rev-parse --verify "$rev^{{commit}}" >/dev/null || GIT_ERRORS+=("protected_revision_$name"); git merge-base --is-ancestor "$rev" HEAD || GIT_ERRORS+=("ancestor_$name"); done
for item in {tags}; do name="${{item%%:*}}"; tag="${{item#*:}}"; git rev-parse --verify "$tag^{{commit}}" >/dev/null || GIT_ERRORS+=("protected_tag_$name"); done
! grep -Eiq 'remote\\.|credential\\.|include\\.|includeIf\\.|extraHeader|sshCommand|proxy|user\\.(name|email)' .git/config || GIT_ERRORS+=("forbidden_git_config")
[ ! -d .git/logs ] || GIT_ERRORS+=("reflog_present")
[ ! -d .git/hooks ] || GIT_ERRORS+=("hooks_present")
[ ! -e .git/objects/info/alternates ] || GIT_ERRORS+=("alternates_present")
git fsck --connectivity-only 'HEAD^{{tree}}' > "$OUTPUT_ROOT/git_fsck.txt" 2>&1 || GIT_ERRORS+=("git_fsck_failed")
if [ "${{#GIT_ERRORS[@]}}" -ne 0 ]; then
  printf '{{"valid":false,"errors":[' > "$OUTPUT_ROOT/git_context.json"
  sep=""; for e in "${{GIT_ERRORS[@]}}"; do printf '%s"%s"' "$sep" "$e" >> "$OUTPUT_ROOT/git_context.json"; sep=","; done
  printf ']}}\\n' >> "$OUTPUT_ROOT/git_context.json"
  printf '{{"valid":false,"exit_code":5,"blocker":"git_context_failed"}}\\n' > "$OUTPUT_ROOT/preflight.json"
  exit 5
fi
printf '{{"valid":true,"head":"%s","tree":"%s","tracked_file_count":%s}}\\n' "$HEAD_EXPECTED" "$TREE_EXPECTED" "$TRACKED_COUNT" > "$OUTPUT_ROOT/git_context.json"
set +e
"$PYTHON_BIN" -m pytest --collect-only -q tests/m11 > "$OUTPUT_ROOT/collect_m11.txt" 2>&1; COLLECT_RC=$?
"$PYTHON_BIN" -m pytest --collect-only -q tests > "$OUTPUT_ROOT/collect_all.txt" 2>&1; COLLECT_ALL_RC=$?
"$PYTHON_BIN" -m pytest --collect-only -q {nodes} > "$OUTPUT_ROOT/collect_four_nodes.txt" 2>&1; COLLECT_FOUR_RC=$?
set -e
if [ "$COLLECT_RC" -ne 0 ] || [ "$COLLECT_ALL_RC" -ne 0 ] || [ "$COLLECT_FOUR_RC" -ne 0 ]; then
  printf '{{"valid":false,"exit_code":6,"blocker":"pytest_collect_failed","collect_m11":%s,"collect_all":%s,"collect_four":%s}}\\n' "$COLLECT_RC" "$COLLECT_ALL_RC" "$COLLECT_FOUR_RC" > "$OUTPUT_ROOT/preflight.json"
  exit 6
fi
if [ ! -f datasets/processed/mbpp/mbpp_tasks.jsonl ] || [ ! -f datasets/processed/humaneval_plus/humaneval_plus_tasks.jsonl ]; then
  printf '{{"valid":false,"exit_code":4,"blocker":"processed_dataset_missing"}}\\n' > "$OUTPUT_ROOT/preflight.json"
  exit 4
fi
DATASET_CHECK="$("$PYTHON_BIN" - <<'PY'
import hashlib, json, pathlib
manifest=json.loads(pathlib.Path('datasets/manifests/processed_test_dataset_v7.json').read_text(encoding='utf-8'))
errors=[]
all_ids=set()
for rel, expected in manifest['derived_file_sha256'].items():
    path=pathlib.Path(rel)
    if not path.is_file():
        errors.append('missing:'+rel); continue
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest.lower()!=str(expected).lower():
        errors.append('sha:'+rel)
    if rel.endswith('.jsonl'):
        for line in path.read_text(encoding='utf-8').splitlines():
            if line.strip():
                all_ids.add(json.loads(line)['task_id'])
missing=sorted(set(manifest['required_task_ids'])-all_ids)
if missing:
    errors.append('missing_required_task_ids')
print(json.dumps({{'valid':not errors,'errors':errors,'processed_dataset_valid':not errors,'required_task_coverage':'complete' if not missing else 'incomplete'}}, sort_keys=True))
PY
)"
printf '%s\\n' "$DATASET_CHECK" > "$OUTPUT_ROOT/processed_dataset_check.json"
printf '%s\\n' "$DATASET_CHECK" | grep -q '"valid": true' || {{ printf '{{"valid":false,"exit_code":4,"blocker":"processed_dataset_invalid"}}\\n' > "$OUTPUT_ROOT/preflight.json"; exit 4; }}
COLLECT_COUNT=$(grep -Eo '[0-9]+ tests? collected' "$OUTPUT_ROOT/collect_m11.txt" | awk '{{print $1}}' | tail -n 1)
printf '{{"valid":true,"source_commit":"%s","source_tree":"%s","collected_m11":%s,"collect_all_success":true,"processed_dataset_present":true,"processed_dataset_valid":true,"git_context_valid":true}}\\n' "$HEAD_EXPECTED" "$TREE_EXPECTED" "${{COLLECT_COUNT:-0}}" > "$OUTPUT_ROOT/preflight.json"
"$PYTHON_BIN" -m pytest -q {nodes} | tee "$OUTPUT_ROOT/pytest_four_nodes.txt"
"$PYTHON_BIN" scripts/run_m11_openeuler_v7_evidence.py "$EVIDENCE_ROOT" | tee "$OUTPUT_ROOT/evidence_runner.txt"
"$PYTHON_BIN" -m pytest tests/m11 -q | tee "$OUTPUT_ROOT/pytest_m11.txt"
"$PYTHON_BIN" -m pytest tests -q | tee "$OUTPUT_ROOT/pytest_all.txt"
'''


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the M11 openEuler V7 gate bundle.")
    parser.add_argument("--dataset-source-bundle", required=True)
    parser.add_argument("--dataset-source-sha256", required=True)
    args = parser.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    commit = git(["rev-parse", "HEAD"])
    tree = git(["rev-parse", "HEAD^{tree}"])
    status = git(["status", "--short", "--untracked-files=no"])
    if status:
        raise SystemExit(f"V6 bundle build requires clean tracked source worktree; status={status}")
    with tempfile.TemporaryDirectory(prefix="m11-v5-") as td:
        parent = Path(td)
        bundle = parent / STAGE_NAME
        bundle.mkdir()
        portable_manifest = build_context(ROOT, bundle / "source", branch_name=git(["branch", "--show-current"]))
        expected = subprocess.check_output(
            ["git", "-c", "core.quotepath=false", "ls-files", "-z"],
            cwd=bundle / "source",
        )
        tracked = [p.decode("utf-8") for p in expected.split(b"\0") if p]
        write(bundle / "source_tracked_files.txt", "\n".join(tracked) + "\n")
        write(bundle / "source_checksums.sha256", "\n".join(f"{digest(bundle/'source'/rel)}  {rel}" for rel in tracked) + "\n")
        extra_files = materialize_extra_datasets(bundle / "source", Path(args.dataset_source_bundle), args.dataset_source_sha256)
        write(bundle / "source_extra_files.json", json.dumps(extra_files, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
        write(bundle / "SOURCE_COMMIT", commit + "\n")
        write(bundle / "SOURCE_TREE", tree + "\n")
        write(bundle / "requirements/m11-openeuler-lock.txt", "cbor2==5.6.5\npytest==9.0.3\n")
        write(bundle / "requirements/m11-openeuler-environment.txt", "OS=openEuler 24.03-LTS-SP3\nPython=3.11\narchitecture=x86_64\n")
        wheel_src = ROOT / "release/private/m11_v2_wheels_tmp2"
        if not wheel_src.exists():
            wheel_src = Path("H:/OA/LiteTest-MAS/release/private/m11_v2_wheels_tmp2")
        if not wheel_src.exists():
            raise SystemExit("Linux wheelhouse missing")
        shutil.copytree(wheel_src, bundle / "wheels")
        wheel_manifest = ROOT / "third_party_manifests/m11_openeuler_wheels_v2.json"
        if wheel_manifest.exists():
            shutil.copy2(wheel_manifest, bundle / "wheels/MANIFEST.json")
        (bundle / "golden_inputs").mkdir()
        golden = ROOT / "experiments/m11/codec_golden_vectors.json"
        if golden.exists():
            shutil.copy2(golden, bundle / "golden_inputs/codec_golden_vectors.json")
        (bundle / "gate_scripts").mkdir()
        for rel in [
            "scripts/audit_m11_codec_installation.py",
            "scripts/audit_m11_socket_transport.py",
            "scripts/audit_m11_memory_policy.py",
            "scripts/audit_m11_sandbox.py",
            "scripts/run_m11_stage2_5_windows_gate.py",
            "scripts/run_m11_openeuler_v4_evidence.py",
            "scripts/run_m11_openeuler_v7_evidence.py",
            "scripts/materialize_m11_processed_test_dataset.py",
            "scripts/verify_m11_processed_test_dataset.py",
            "scripts/verify_m11_tcp_ack_evidence.py",
        ]:
            src = ROOT / rel
            if src.exists():
                shutil.copy2(src, bundle / "gate_scripts" / src.name)
        (bundle / "output").mkdir()
        (bundle / "negative_inputs").mkdir()
        if not V5_TCP_EVIDENCE.exists():
            raise SystemExit(f"V5 TCP negative evidence missing: {V5_TCP_EVIDENCE}")
        shutil.copy2(V5_TCP_EVIDENCE, bundle / "negative_inputs/v5_tcp.json")
        write(bundle / "run_openeuler_gate.sh", run_script_text())
        (bundle / "run_openeuler_gate.sh").chmod(0o755)
        manifest = {
            "bundle_name": STAGE_NAME,
            "source_commit": commit,
            "source_tree": tree,
            "expected_tracked_count": len(tracked),
            "extra_source_files": extra_files,
            "processed_dataset": {
                "manifest": "source/datasets/manifests/processed_test_dataset_v7.json",
                "source_type": "immutable_prior_gate_fixture",
                "source_bundle_sha256": args.dataset_source_sha256.lower(),
                "materialization_receipt": "bundle_dataset_materialization_receipt.json",
            },
            "four_historical_nodes": FOUR_NODES,
            "portable_git_context": portable_manifest,
            "codec": {"name": "canonical_cbor", "library": "cbor2", "version": "5.6.5"},
            "v5_tcp_negative_evidence_sha256": digest(bundle / "negative_inputs/v5_tcp.json"),
            "python_entrypoint": "python3",
            "top_level": STAGE_NAME,
        }
        write(bundle / "MANIFEST.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
        lines = []
        for p in sorted(x for x in bundle.rglob("*") if x.is_file() and x.name != "CHECKSUMS.sha256"):
            lines.append(f"{digest(p)}  {p.relative_to(bundle).as_posix()}")
        write(bundle / "CHECKSUMS.sha256", "\n".join(lines) + "\n")
        if ARCHIVE.exists():
            ARCHIVE.unlink()
        with tarfile.open(ARCHIVE, "w:gz") as tf:
            tf.add(bundle, arcname=STAGE_NAME)
    print(json.dumps({"archive": str(ARCHIVE), "sha256": digest(ARCHIVE), "source_commit": commit, "source_tree": tree}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
