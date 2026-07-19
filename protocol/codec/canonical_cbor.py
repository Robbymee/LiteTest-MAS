from __future__ import annotations

from typing import Any


class CanonicalCborCodec:
    name = "canonical_cbor"

    def __init__(self) -> None:
        try:
            import cbor2  # type: ignore
        except Exception as exc:  # pragma: no cover - environment dependent
            raise RuntimeError("cbor2 is not installed; M11 freeze is blocked") from exc
        self._cbor2 = cbor2

    def encode(self, value: dict[str, Any]) -> bytes:
        return self._cbor2.dumps(value, canonical=True)

    def decode(self, payload: bytes) -> dict[str, Any]:
        return self._cbor2.loads(payload)
