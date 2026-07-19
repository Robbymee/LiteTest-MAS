from __future__ import annotations

from typing import Any, Protocol


class PayloadCodec(Protocol):
    name: str

    def encode(self, value: dict[str, Any]) -> bytes: ...

    def decode(self, payload: bytes) -> dict[str, Any]: ...
