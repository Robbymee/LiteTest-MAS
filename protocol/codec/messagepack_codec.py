from __future__ import annotations

from typing import Any


class MessagePackCodec:
    name = "messagepack_ordered"

    def __init__(self) -> None:
        try:
            import msgpack  # type: ignore
        except Exception as exc:  # pragma: no cover - environment dependent
            raise RuntimeError("msgpack is not installed; fallback codec is unavailable") from exc
        self._msgpack = msgpack

    def encode(self, value: dict[str, Any]) -> bytes:
        ordered = {key: value[key] for key in sorted(value)}
        return self._msgpack.packb(ordered, use_bin_type=True)

    def decode(self, payload: bytes) -> dict[str, Any]:
        return self._msgpack.unpackb(payload, raw=False)
