from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from protocol.transport.transport_event_verifier import verify_ledgers


def _json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _jsonl(path: str) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    p = argparse.ArgumentParser(description="Independently reconstruct M11 V8 runtime transport evidence")
    p.add_argument("--sender-ledger", required=True); p.add_argument("--receiver-ledger", required=True)
    p.add_argument("--target-manifest", required=True); p.add_argument("--scenario-manifest", required=True)
    p.add_argument("--runtime-metadata", required=True); p.add_argument("--module-hash-manifest", required=True)
    p.add_argument("--summary", required=True); p.add_argument("--output", required=True)
    args = p.parse_args()
    result = verify_ledgers(_jsonl(args.sender_ledger), _jsonl(args.receiver_ledger), _json(args.target_manifest),
                            _json(args.scenario_manifest)["scenario"], scenario_manifest=_json(args.scenario_manifest),
                            runtime_metadata=_json(args.runtime_metadata), module_hash_manifest=_json(args.module_hash_manifest),
                            summary=_json(args.summary), repository_root=ROOT)
    out = Path(args.output); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "scenario": result["scenario"], "violations": result["violations"]}, sort_keys=True))
    return 0 if result["status"] == "verified" else 1


if __name__ == "__main__":
    raise SystemExit(main())
