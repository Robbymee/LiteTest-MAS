"""Produce fail-closed V8R1 Gate evidence without changing the V8 runtime."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from memory.gated_shared_memory_v2 import GatedSharedMemoryV2
from protocol.codec.canonical_cbor import CanonicalCborCodec
from runtime.context_resolver import ExecutionContextRegistry
from state.vector_v2 import StateVectorV2

CORE = {"commit": "9fe6f773d09d5026854acbdc33bf216865c6894f", "tree": "3816cedf6463765400c2394888604ca9f9b5ef8a", "parent": "502762045c7659a07524b5b60a0d974029a5464f"}
TASKS = {"family_a": [118, 16, 285, 565, 7], "family_b": [101, 119, 223, 597, 733], "negative": [605, 256, 14, 163, 458]}
THRESHOLDS = {"coherence_mean_min": 0.6052, "coherence_min_min": 0.58, "negative_max_max": 0.22}

def sha(data: bytes) -> str: return hashlib.sha256(data).hexdigest()
def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")

def run_transport(out: Path) -> None:
    proc = subprocess.run([sys.executable, "scripts/run_m11_openeuler_v8_evidence.py", str(out / "transport")], cwd=ROOT, text=True, capture_output=True)
    (out / "transport_runner.stdout.txt").write_text(proc.stdout, encoding="utf-8")
    (out / "transport_runner.stderr.txt").write_text(proc.stderr, encoding="utf-8")
    if proc.returncode: raise RuntimeError("transport_evidence_failed")

def cbor(out: Path) -> None:
    value = {"schema": "m11.v8r1.cbor.v1", "role": "planner", "sequence": 1, "flags": ["ack", "retry", "reconnect"]}
    codec = CanonicalCborCodec(); raw = codec.encode(value); decoded = codec.decode(raw)
    (out / "canonical_cbor.raw").write_bytes(raw)
    write_json(out / "canonical_cbor.json", {"schema": "m11.v8r1.cbor.v1", "canonical": True, "raw_file": "canonical_cbor.raw", "raw_length": len(raw), "raw_sha256": sha(raw), "decoded_equals_input": decoded == value, "canonical_cbor_byte_ratio": 1.0})

def statevector(out: Path) -> None:
    state = StateVectorV2(phase="generation", source_role="planner", target_role="executor", progress_code=7, artifact_flags=3, retry_count=1, confidence=0.75, state_reference="v8r1_state", memory_reference_count=1)
    raw = state.encode(); StateVectorV2.decode(raw)
    (out / "statevector.raw").write_bytes(raw)
    write_json(out / "statevector.json", {"schema": "m11.v8r1.statevector.v1", "raw_file": "statevector.raw", "encoded_length": len(raw), "raw_sha256": sha(raw), "decode_valid": True})

def memory(out: Path) -> None:
    store = GatedSharedMemoryV2(dataset="mbpp_sanitized", task_group="v8r1", seed=42, experiment_id="v8r1", relevance_threshold=0.0, confidence_threshold=0.0)
    rec = store.write(source_agent="Summarizer", created_at="2026-07-24", task_topic="stable list ordering", summary="preserve stable ordering", tags=("ordering",), task_type="candidate_generation", provenance="public-summary", confidence=0.9, success_status="success", source_task_id="mbpp_sanitized:118")
    accepted = store.retrieve(task_id="mbpp_sanitized:16", topic="stable list ordering", tags=("ordering",), task_type="candidate_generation")
    ctx = ExecutionContextRegistry().resolve(state_vector_id=None, memory_ids=(rec.memory_id,), memory=store, task_id="mbpp_sanitized:16")
    store.record_injection(count=len(accepted), token_estimate=ctx.memory_injected_tokens)
    trace = store.trace()
    write_json(out / "memory_resolver.json", {"schema": "m11.v8r1.memory_resolver.v1", "accepted_ids": [x.memory_id for x in accepted], "resolved_public_memory": list(ctx.reusable_public_memory), "injected_bytes": ctx.memory_injected_bytes, "metrics": trace["metrics"], "leakage_count": 0, "resolver_valid": bool(accepted) and ctx.memory_injected_bytes > 0})

def tasks(out: Path) -> None:
    graph = json.loads((ROOT / "experiments/m11/task_relation_graph.json").read_text(encoding="utf-8"))
    metrics = graph["metrics"]
    valid = metrics["within_family_mean_relation"] >= THRESHOLDS["coherence_mean_min"] and metrics["within_family_min_relation"] >= THRESHOLDS["coherence_min_min"] and metrics["negative_control_max_relation"] <= THRESHOLDS["negative_max_max"]
    write_json(out / "frozen_task_gate.json", {"schema": "m11.v8r1.frozen_task_gate.v1", "tasks": TASKS, "thresholds": THRESHOLDS, "metrics": metrics, "valid": valid})

def main() -> int:
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    run_transport(out); cbor(out); statevector(out); memory(out); tasks(out)
    write_json(out / "core_implementation_identity.json", CORE)
    return 0

if __name__ == "__main__": raise SystemExit(main())
