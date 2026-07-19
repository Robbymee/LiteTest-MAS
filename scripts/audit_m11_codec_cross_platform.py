from __future__ import annotations

import importlib.util
import json


def main() -> int:
    result = {
        "valid": False,
        "codec_frozen": False,
        "windows_cbor2_available": importlib.util.find_spec("cbor2") is not None,
        "windows_msgpack_available": importlib.util.find_spec("msgpack") is not None,
        "openeuler_verified": False,
        "blocker": "Codec dependency parity is not verified on Windows and openEuler.",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
