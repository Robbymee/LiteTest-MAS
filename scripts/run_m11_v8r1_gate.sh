#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/output"; EVID="$ROOT/evidence"; mkdir -p "$OUT" "$EVID"
PYTHON_BIN="${PYTHON_BIN:-python3}"
mkdir -p "$ROOT/.runtime_site"
"$PYTHON_BIN" -m pip install --no-index --find-links "$ROOT/wheels" --target "$ROOT/.runtime_site" -r "$ROOT/requirements.txt"
export PYTHONPATH="$ROOT/.runtime_site:$ROOT/source${PYTHONPATH:+:$PYTHONPATH}"
test "$(cat "$ROOT/SOURCE_COMMIT")" = "9fe6f773d09d5026854acbdc33bf216865c6894f"
test "$(cat "$ROOT/SOURCE_TREE")" = "3816cedf6463765400c2394888604ca9f9b5ef8a"
test "$(cat "$ROOT/SOURCE_PARENT")" = "502762045c7659a07524b5b60a0d974029a5464f"
"$PYTHON_BIN" "$ROOT/source/scripts/materialize_m11_processed_test_dataset.py" --source-bundle "$M11_DATASET_SOURCE_BUNDLE" --expected-bundle-sha256 "$(cat "$ROOT/DATASET_SOURCE_BUNDLE_SHA256")" --manifest "$ROOT/source/datasets/manifests/processed_test_dataset_v7.json" --target-root "$ROOT/source" --receipt "$OUT/dataset_provenance.json"
cp -a "$ROOT/windows_evidence/." "$EVID/windows"
"$PYTHON_BIN" "$ROOT/source/scripts/run_m11_v8r1_evidence.py" "$EVID/openeuler"
cmp "$EVID/windows/statevector.raw" "$EVID/openeuler/statevector.raw"
cmp "$EVID/windows/canonical_cbor.raw" "$EVID/openeuler/canonical_cbor.raw"
"$PYTHON_BIN" -m pytest -q tests/m11 | tee "$OUT/tests_m11.txt"
"$PYTHON_BIN" -m pytest -q -rs tests | tee "$OUT/tests_full.txt"
"$PYTHON_BIN" -m pytest -q tests/test_competition_delivery_audit.py::test_repository_audit_reports_real_gaps_and_preserves_protected_revisions | tee "$OUT/delivery_audit.txt"
"$PYTHON_BIN" - <<'PY' > "$OUT/skip.json"
import json, pathlib, re
t=pathlib.Path('output/tests_full.txt').read_text(encoding='utf-8')
print(json.dumps({'schema':'m11.v8r1.skip.v1','summary':t.splitlines()[-1], 'skip_output_present':'skipped' in t, 'node_id':None, 'reason':None, 'acceptable':False},sort_keys=True))
PY
"$PYTHON_BIN" - <<'PY' > "$OUT/security_audit.json"
import json, pathlib, sys
sys.path.insert(0,'source')
from protocol.transport.transport_evidence_security import scan_evidence
files=[p for p in pathlib.Path('evidence').rglob('*') if p.suffix in {'.json','.jsonl'}]
print(json.dumps(scan_evidence(files),sort_keys=True))
PY
"$PYTHON_BIN" "$ROOT/source/scripts/package_m11_v8r1_results.py" "$ROOT" "$ROOT/m11_openeuler_gate_results_v8r1_20260724.tar.gz"
