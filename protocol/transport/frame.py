from __future__ import annotations

import hashlib
import json
import struct
from dataclasses import dataclass
from enum import IntEnum
from typing import Any


class MessageType(IntEnum):
    HELLO = 1
    ACK = 2
    CAPABILITY_REGISTRATION = 3
    CAPABILITY_UPDATE = 4
    ACTION = 5
    STATE = 6
    MEMORY = 7
    ERROR = 8
    HELLO_ACK = 9
    REGISTRATION_ACK = 10
    RETRY = 11
    RECONNECT = 12
    SHUTDOWN = 13
    SHUTDOWN_ACK = 14


MAGIC = b"M11F"
VERSION = 1
HEADER = struct.Struct(">4sBBHQQ16s16sII")
HEADER_BYTES = HEADER.size


def canonical_payload(data: dict[str, Any]) -> bytes:
    """Deterministic payload codec used until CBOR/MessagePack is frozen."""
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def payload_hash(payload: bytes) -> bytes:
    return hashlib.sha256(payload).digest()[:4]


@dataclass(frozen=True)
class Frame:
    message_type: MessageType
    sequence_id: int
    message_id_int: int
    sender_id: bytes
    receiver_id: bytes
    payload: bytes
    flags: int = 0

    def encode(self) -> bytes:
        if len(self.sender_id) > 16 or len(self.receiver_id) > 16:
            raise ValueError("sender/receiver id too long")
        if len(self.payload) > 8 * 1024 * 1024:
            raise ValueError("payload too large")
        checksum = int.from_bytes(payload_hash(self.payload), "big")
        header = HEADER.pack(
            MAGIC,
            VERSION,
            self.flags,
            int(self.message_type),
            self.sequence_id,
            self.message_id_int,
            self.sender_id.ljust(16, b"\0"),
            self.receiver_id.ljust(16, b"\0"),
            len(self.payload),
            checksum,
        )
        return header + self.payload

    @classmethod
    def decode(cls, data: bytes) -> "Frame":
        if len(data) < HEADER_BYTES:
            raise ValueError("malformed frame")
        magic, version, flags, msg_type, sequence_id, message_id_int, sender, receiver, length, checksum = HEADER.unpack(
            data[:HEADER_BYTES]
        )
        if magic != MAGIC or version != VERSION:
            raise ValueError("version mismatch")
        payload = data[HEADER_BYTES:]
        if len(payload) != length:
            raise ValueError("payload length mismatch")
        if int.from_bytes(payload_hash(payload), "big") != checksum:
            raise ValueError("checksum failure")
        return cls(MessageType(msg_type), sequence_id, message_id_int, sender.rstrip(b"\0"), receiver.rstrip(b"\0"), payload, flags)
