"""CompactProtocol V3 binary action frames for session-local references."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Iterable


MAGIC = b"C3"
VERSION = 3
ACTION = 1
_HEADER = struct.Struct(">2sBBBBHHHHH")


@dataclass(frozen=True)
class BinaryActionFrame:
    """One V3 data-plane action using compact session-local numeric IDs."""

    message_type: int
    sender_id: int
    receiver_id: int
    capability_id: int
    task_ref: int
    state_ref: int
    flags: int = 0
    memory_refs: tuple[int, ...] = ()

    def encode(self) -> bytes:
        """Encode a bounded frame with a fixed header and memory-ID tail."""
        values = (
            self.message_type,
            self.sender_id,
            self.receiver_id,
            self.capability_id,
            self.task_ref,
            self.state_ref,
            self.flags,
            len(self.memory_refs),
        )
        if any(not 0 <= value <= 0xFFFF for value in values) or self.message_type > 0xFF:
            raise ValueError("binary frame field out of range")
        if any(not 0 <= value <= 0xFFFF for value in self.memory_refs):
            raise ValueError("binary memory reference out of range")
        header = _HEADER.pack(
            MAGIC,
            VERSION,
            self.message_type,
            self.sender_id,
            self.receiver_id,
            self.capability_id,
            self.task_ref,
            self.state_ref,
            self.flags,
            len(self.memory_refs),
        )
        return header + b"".join(struct.pack(">H", value) for value in self.memory_refs)

    @classmethod
    def decode(cls, payload: bytes) -> "BinaryActionFrame":
        """Decode a V3 frame and reject malformed headers or tails."""
        if len(payload) < _HEADER.size:
            raise ValueError("binary frame is truncated")
        magic, version, message_type, sender, receiver, capability, task, state, flags, memory_count = _HEADER.unpack(payload[: _HEADER.size])
        expected = _HEADER.size + 2 * memory_count
        if magic != MAGIC or version != VERSION or len(payload) != expected:
            raise ValueError("invalid binary frame")
        references = tuple(
            struct.unpack(">H", payload[offset : offset + 2])[0]
            for offset in range(_HEADER.size, len(payload), 2)
        )
        return cls(message_type, sender, receiver, capability, task, state, flags, references)


def frame_from_ids(
    *,
    sender_id: int,
    receiver_id: int,
    capability_id: int,
    task_ref: int,
    state_ref: int,
    memory_refs: Iterable[int] = (),
    flags: int = 0,
) -> BinaryActionFrame:
    """Create the standard V3 action frame."""
    return BinaryActionFrame(ACTION, sender_id, receiver_id, capability_id, task_ref, state_ref, flags, tuple(memory_refs))
