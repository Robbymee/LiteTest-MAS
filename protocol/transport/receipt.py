from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class TransportReceipt:
    transport_name: str
    connection_id: str
    message_id: str
    message_type: str
    send_attempt: int
    frame_header_bytes: int
    payload_bytes: int
    total_bytes_written: int
    ack_bytes: int
    retry_bytes: int
    timestamp: str
    success: bool

    def as_dict(self) -> dict[str, object]:
        return asdict(self)
