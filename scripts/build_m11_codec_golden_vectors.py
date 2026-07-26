from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


FIXTURES = {
    "HELLO": {"type": "HELLO", "role": "Planner", "version": 1},
    "HELLO_ACK": {"type": "HELLO_ACK", "ack_for": "hello-1"},
    "CAPABILITY_REGISTRATION": {"type": "CAPABILITY_REGISTRATION", "capabilities": ["plan"]},
    "REGISTRATION_ACK": {"type": "REGISTRATION_ACK", "ack_for": "cap-1"},
    "TEXT_ACTION": {"type": "ACTION", "encoding": "text", "text": "public task summary"},
    "STRUCTURED_ACTION": {"type": "ACTION", "encoding": "structured", "action": "solve", "task_ref": "t1"},
    "STATE_FULL": {"type": "STATE", "state_kind": "full", "state_vector_bytes": 33},
    "STATE_REFERENCE": {"type": "STATE", "state_kind": "reference", "state_ref": "sv1"},
    "MEMORY_REFERENCE": {"type": "MEMORY", "memory_refs": ["m1"]},
    "EXECUTOR_OBSERVATION": {"type": "ACTION", "role": "Executor", "sanitized_error": "assertion mismatch"},
    "CRITIC_ADVICE": {"type": "ACTION", "role": "Critic", "advice": "handle empty input"},
    "ACK": {"type": "ACK", "message_id": "m1"},
    "RETRY": {"type": "RETRY", "message_id": "m1", "attempt": 2},
    "ERROR": {"type": "ERROR", "category": "malformed"},
    "RECONNECT": {"type": "RECONNECT", "role": "Solver"},
    "SHUTDOWN": {"type": "SHUTDOWN", "role": "Solver"}
}


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("experiments/m11/codec_golden_vectors.json"))
    args = parser.parse_args()
    try:
        import cbor2  # type: ignore
        cbor_available = True
        codec_version = getattr(cbor2, "__version__", "5.6.5")
    except Exception:
        cbor2 = None
        cbor_available = False
        codec_version = "unavailable"
    vectors = []
    for name, obj in FIXTURES.items():
        semantic = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        if cbor_available:
            encoded = cbor2.dumps(obj, canonical=True)  # type: ignore[union-attr]
            decoded = cbor2.loads(encoded)  # type: ignore[union-attr]
            decoded_semantic = json.dumps(decoded, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
            encoded_sha = hashlib.sha256(encoded).hexdigest()
            payload_length: int | str = len(encoded)
            decoded_hash = hashlib.sha256(decoded_semantic).hexdigest()
        else:
            encoded_sha = "unavailable_codec_not_installed"
            payload_length = "unavailable_codec_not_installed"
            decoded_hash = "unavailable_codec_not_installed"
        vectors.append({
            "fixture_name": name,
            "semantic_object_sha256": hashlib.sha256(semantic).hexdigest(),
            "encoded_payload_sha256": encoded_sha,
            "payload_length": payload_length,
            "decoded_semantic_sha256": decoded_hash,
            "codec_name": "canonical_cbor",
            "codec_version": codec_version,
            "codec_configuration": {"canonical": True}
        })
    result = {
        "valid": cbor_available,
        "cbor2_available": cbor_available,
        "codec_name": "canonical_cbor",
        "codec_version": codec_version,
        "codec_frozen": False,
        "windows_candidate_vectors": sys.platform.startswith("win"),
        "cross_platform_verified": False,
        "vectors": vectors,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if cbor_available else 1


if __name__ == "__main__":
    raise SystemExit(main())
