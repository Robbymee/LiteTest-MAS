from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from protocol.transport.receipt import TransportReceipt


@dataclass(frozen=True)
class TransportMessage:
    message_id: str
    message_type: str
    sender_id: str
    receiver_id: str
    payload: bytes


class Transport(Protocol):
    name: str
    connection_id: str

    def send(self, message: TransportMessage) -> TransportReceipt: ...

    def receive(self) -> TransportMessage | None: ...
