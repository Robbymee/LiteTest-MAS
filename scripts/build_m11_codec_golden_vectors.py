from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path


FIXTURES = {
    "HELLO": {"type": "HELLO", "role": "Planner", "version": 1},
    "CAPABILITY_REGISTRATION": {"type": "CAPABILITY_REGISTRATION", "capabilities": ["plan"]},
    "ACTION": {"type": "ACTION", "action": "solve", "task_ref": "t1"},
    "STATE": {"type": "STATE", "state_ref": "sv1"},
    "MEMORY": {"type": "MEMORY", "memory_refs": ["m1"]},
    "ACK": {"type": "ACK", "message_id": "m1"},
    "ERROR": {"type": "ERROR", "category": "malformed"},
    "RECONNECT": {"type": "RECONNECT", "role": "Solver"}
}


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("experiments/m11/codec_golden_vectors.json"))
    args = parser.parse_args()
    cbor_available = importlib.util.find_spec("cbor2") is not None
    msgpack_available = importlib.util.find_spec("msgpack") is not None
    vectors = []
    for name, obj in FIXTURES.items():
        semantic = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        vectors.append({
            "name": name,
            "semantic_object_hash": hashlib.sha256(semantic).hexdigest(),
            "encoded_payload_sha256": "unavailable_codec_not_frozen",
            "payload_length": "unavailable_codec_not_frozen",
            "decoded_object_hash": "unavailable_codec_not_frozen"
        })
    result = {"valid": False, "cbor2_available": cbor_available, "msgpack_available": msgpack_available, "codec_frozen": False, "vectors": vectors}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
