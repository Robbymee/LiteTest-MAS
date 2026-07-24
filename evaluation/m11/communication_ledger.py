from __future__ import annotations

from dataclasses import asdict, dataclass

from protocol.transport.receipt import TransportReceipt


@dataclass
class CommunicationLedger:
    natural_language_characters_transmitted: int = 0
    natural_language_tokens_transmitted: int = 0
    structured_text_tokens_transmitted: int = 0
    binary_nontext_bytes: int = 0
    application_wire_bytes: int = 0
    frame_header_bytes: int = 0
    payload_bytes: int = 0
    ack_bytes: int = 0
    retry_bytes: int = 0
    handshake_bytes: int = 0
    registration_bytes: int = 0
    action_bytes: int = 0
    state_bytes: int = 0
    memory_bytes: int = 0
    llm_visible_prompt_tokens: int | str = "unavailable"
    provider_prompt_tokens: int = 0
    provider_completion_tokens: int = 0
    message_count: int = 0
    model_request_count: int = 0
    total_wall_time: float | str = "unavailable"
    provider_latency: float | str = "unavailable"
    transport_latency: float | str = "unavailable"

    def add_receipt(self, receipt: TransportReceipt) -> None:
        # A protocol byte is charged exactly once: at its actual socket write.
        actual = receipt.actual_bytes_written or receipt.total_bytes_written
        self.application_wire_bytes += actual
        self.frame_header_bytes += receipt.frame_header_bytes
        self.payload_bytes += receipt.payload_bytes
        self.ack_bytes += receipt.ack_bytes
        self.retry_bytes += receipt.retry_bytes
        self.message_count += 1

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def audit_no_double_count(receipts: list[TransportReceipt], protocol_total_bytes: int) -> bool:
    return protocol_total_bytes == sum(r.actual_bytes_written or r.total_bytes_written for r in receipts)
