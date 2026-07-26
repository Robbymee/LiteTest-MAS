"""Fail-closed result packager for a completed V8R1 Gate run."""
from __future__ import annotations
import argparse, hashlib, json, tarfile
from pathlib import Path

REQUIRED = ("evidence/openeuler/transport/production_transport_event_ledger_normal_sender.jsonl", "evidence/openeuler/transport/production_transport_event_ledger_normal_receiver.jsonl", "evidence/openeuler/transport/production_transport_event_ledger_retry_sender.jsonl", "evidence/openeuler/transport/production_transport_event_ledger_retry_receiver.jsonl", "evidence/openeuler/transport/production_transport_event_ledger_reconnect_sender.jsonl", "evidence/openeuler/transport/production_transport_event_ledger_reconnect_receiver.jsonl", "evidence/openeuler/canonical_cbor.raw", "evidence/openeuler/canonical_cbor.json", "evidence/openeuler/statevector.raw", "evidence/openeuler/statevector.json", "evidence/openeuler/memory_resolver.json", "evidence/openeuler/frozen_task_gate.json", "evidence/openeuler/core_implementation_identity.json", "output/tests_m11.txt", "output/tests_full.txt", "output/delivery_audit.txt", "output/security_audit.json", "output/dataset_provenance.json", "output/skip.json", "GATE_ORCHESTRATION_COMMIT", "GATE_ORCHESTRATION_TREE", "SOURCE_COMMIT", "SOURCE_TREE", "SOURCE_PARENT", "DATASET_SOURCE_BUNDLE_SHA256", "BUNDLE_SHA256", "PLATFORM_IDENTITY.json")
def digest(path):
 h=hashlib.sha256();
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''): h.update(b)
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('archive',type=Path);a=p.parse_args(); missing=[x for x in REQUIRED if not (a.root/x).is_file()]
 if missing: print(json.dumps({'valid':False,'missing_required':missing},indent=2));return 2
 files=[]
 for path in sorted(x for x in a.root.rglob('*') if x.is_file() and x != a.archive): files.append({'path':path.relative_to(a.root).as_posix(),'size':path.stat().st_size,'sha256':digest(path)})
 manifest={'schema':'m11.v8r1.result_manifest.v1','files':files,'core_implementation_commit':(a.root/'SOURCE_COMMIT').read_text().strip(),'core_implementation_tree':(a.root/'SOURCE_TREE').read_text().strip(),'gate_orchestration_commit':(a.root/'GATE_ORCHESTRATION_COMMIT').read_text().strip(),'gate_orchestration_tree':(a.root/'GATE_ORCHESTRATION_TREE').read_text().strip(),'dataset_source_bundle_sha256':(a.root/'DATASET_SOURCE_BUNDLE_SHA256').read_text().strip(),'bundle_sha256':(a.root/'BUNDLE_SHA256').read_text().strip(),'platform_identity':json.loads((a.root/'PLATFORM_IDENTITY.json').read_text())}
 (a.root/'RESULT_MANIFEST.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
 with tarfile.open(a.archive,'w:gz') as tf:
  for path in sorted(x for x in a.root.rglob('*') if x.is_file() and x != a.archive): tf.add(path,arcname=path.relative_to(a.root).as_posix(),recursive=False)
 print(json.dumps({'valid':True,'archive':str(a.archive),'sha256':digest(a.archive)}));return 0
if __name__=='__main__':raise SystemExit(main())
