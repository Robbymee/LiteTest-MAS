from __future__ import annotations

import json
import sys


def main() -> int:
    try:
        import cbor2  # type: ignore
        version = getattr(cbor2, "__version__", "5.6.5")
        encoded = cbor2.dumps({"a": 1, "b": [2, b"x"]}, canonical=True)
        decoded_ok = cbor2.loads(encoded) == {"a": 1, "b": [2, b"x"]}
        result = {"valid": decoded_ok, "codec": "canonical_cbor", "package": "cbor2", "version": version}
    except Exception as exc:
        result = {"valid": False, "codec": "canonical_cbor", "error": str(exc)}
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
