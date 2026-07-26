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
    sender_pid: int | None = None
    receiver_pid: int | None = None
    send_call_count: int = 0
    recv_call_count: int = 0
    actual_bytes_written: int = 0
    actual_bytes_read: int = 0
    ack_bytes_written: int = 0
    retry_bytes_written: int = 0
    reconnect_bytes_written: int = 0
    data_frame_bytes_written: int = 0
    hello_frame_bytes_written: int = 0
    registration_frame_bytes_written: int = 0
    shutdown_frame_bytes_written: int = 0
    total_application_bytes_written: int = 0
    total_application_bytes_read: int = 0
    send_started_at: str | None = None
    send_finished_at: str | None = None
    receive_finished_at: str | None = None

    def as_dict(self) -> dict[str, object]:
        return asdict(self)
