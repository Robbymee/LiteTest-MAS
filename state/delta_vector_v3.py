"""Full and delta StateVector transport for CompactProtocol V3."""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass
from typing import Any


FIELDS = ("phase", "progress_code", "retry_count", "error_code")
FULL = b"F"
DELTA = b"D"
_HEADER = struct.Struct(">BHH")


@dataclass(frozen=True)
class StatePacket:
    """A state payload with sequence metadata and full-state fallback signal."""

    payload: bytes
    is_full: bool
    sequence: int
    fallback: bool = False


class DeltaStateCodec:
    """Encode full state once, then ordered changed-field deltas."""

    def __init__(self) -> None:
        self._last_sent: dict[str, Any] | None = None
        self._last_received: dict[str, Any] | None = None
        self._sent_sequence = 0
        self._received_sequence = 0
        self.fallback_count = 0

    def encode(self, state: dict[str, Any], *, force_full: bool = False) -> StatePacket | None:
        """Return None for unchanged state, otherwise a full or delta packet."""
        normalized = {field: state.get(field) for field in FIELDS}
        if self._last_sent == normalized and not force_full:
            return None
        self._sent_sequence += 1
        if self._last_sent is None or force_full:
            payload = FULL + _HEADER.pack(0, self._sent_sequence, 0) + self._json(normalized)
            self._last_sent = normalized
            return StatePacket(payload, True, self._sent_sequence)
        changed = {field: value for field, value in normalized.items() if self._last_sent.get(field) != value}
        mask = sum(1 << index for index, field in enumerate(FIELDS) if field in changed)
        payload = DELTA + _HEADER.pack(mask, self._sent_sequence, self._sent_sequence - 1) + self._json(changed)
        self._last_sent = normalized
        return StatePacket(payload, False, self._sent_sequence)

    def decode(self, payload: bytes) -> dict[str, Any]:
        """Restore full state or validate delta sequence against prior state."""
        if len(payload) < 1 + _HEADER.size:
            raise ValueError("truncated state packet")
        kind = payload[:1]
        mask, sequence, base = _HEADER.unpack(payload[1 : 1 + _HEADER.size])
        values = json.loads(payload[1 + _HEADER.size :].decode("utf-8"))
        if kind == FULL:
            if mask != 0 or base != 0 or set(values) - set(FIELDS):
                raise ValueError("invalid full state packet")
            state = {field: values.get(field) for field in FIELDS}
        elif kind == DELTA:
            if self._last_received is None or base != self._received_sequence:
                self.fallback_count += 1
                raise ValueError("state delta requires full-state fallback")
            expected = {field for index, field in enumerate(FIELDS) if mask & (1 << index)}
            if set(values) != expected:
                raise ValueError("state delta mask mismatch")
            state = {**self._last_received, **values}
        else:
            raise ValueError("unknown state packet type")
        self._last_received = state
        self._received_sequence = sequence
        return state

    @staticmethod
    def _json(value: dict[str, Any]) -> bytes:
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
