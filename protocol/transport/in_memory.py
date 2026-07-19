from __future__ import annotations

import itertools
from collections import deque

from protocol.transport.base import TransportMessage
from protocol.transport.frame import Frame, HEADER_BYTES, MessageType
from protocol.transport.receipt import TransportReceipt, utc_now


class InMemoryTransport:
    """Unit-test transport. It measures encoded frame bytes but is not formal transport evidence."""

    name = "in_memory"

    def __init__(self, connection_id: str = "mem-conn") -> None:
        self.connection_id = connection_id
        self._queue: deque[TransportMessage] = deque()
        self._counter = itertools.count(1)
        self.receipts: list[TransportReceipt] = []

    def send(self, message: TransportMessage) -> TransportReceipt:
        mid = next(self._counter)
        frame = Frame(
            MessageType[message.message_type],
            sequence_id=1,
            message_id_int=mid,
            sender_id=message.sender_id.encode("ascii", "ignore")[:16],
            receiver_id=message.receiver_id.encode("ascii", "ignore")[:16],
            payload=message.payload,
        )
        encoded = frame.encode()
        self._queue.append(message)
        receipt = TransportReceipt(
            self.name,
            self.connection_id,
            message.message_id,
            message.message_type,
            1,
            HEADER_BYTES,
            len(message.payload),
            len(encoded),
            ack_bytes=0,
            retry_bytes=0,
            timestamp=utc_now(),
            success=True,
        )
        self.receipts.append(receipt)
        return receipt

    def receive(self) -> TransportMessage | None:
        return self._queue.popleft() if self._queue else None
