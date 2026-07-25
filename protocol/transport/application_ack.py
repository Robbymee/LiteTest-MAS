from __future__ import annotations

import hashlib
import json
import os
import socket
import time
from dataclasses import dataclass, field
from typing import Any

from protocol.transport.base import TransportMessage
from protocol.transport.tcp_socket import TcpSocketTransport
from protocol.transport.receipt import utc_now
from protocol.transport.transport_event_ledger import TransportEventLedger


ACK_PROTOCOL_VERSION = "m11.application_ack.v1"
TRANSPORT_PROTOCOL_VERSION = "m11.tcp_frame.v1"
PRODUCTION_ACK_MODULE = "protocol.transport.application_ack"
ACK_REQUIRED_MESSAGE_TYPES = {"ACTION", "STATE", "MEMORY", "ERROR"}
ACK_EXEMPT_MESSAGE_TYPES = {"ACK", "HELLO", "HELLO_ACK", "CAPABILITY_REGISTRATION", "REGISTRATION_ACK", "SHUTDOWN", "SHUTDOWN_ACK", "RETRY", "RECONNECT"}


def _payload(value: dict[str, Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _decode_application_payload(payload: bytes, codec: str) -> dict[str, Any]:
    if codec == "json":
        value = json.loads(payload.decode("utf-8")) if payload else {}
    elif codec == "canonical_cbor":
        from protocol.codec.canonical_cbor import CanonicalCborCodec
        value = CanonicalCborCodec().decode(payload) if payload else {}
    else:
        raise ValueError(f"unsupported application payload codec: {codec}")
    if not isinstance(value, dict):
        raise ValueError("application payload must be an object")
    return value


def _encode_application_payload(value: dict[str, Any], codec: str) -> bytes:
    if codec == "json":
        return _payload(value)
    if codec == "canonical_cbor":
        from protocol.codec.canonical_cbor import CanonicalCborCodec
        return CanonicalCborCodec().encode(value)
    raise ValueError(f"unsupported application payload codec: {codec}")


def _hash_values(values: list[str]) -> str:
    return hashlib.sha256("\n".join(sorted(values)).encode("utf-8")).hexdigest()


def _ack_message(app_message_id: str, sender: str = "server", receiver: str = "client") -> TransportMessage:
    return TransportMessage(
        f"ack-{app_message_id}",
        "ACK",
        sender,
        receiver,
        _payload({"ack_for": app_message_id, "ack_protocol_version": ACK_PROTOCOL_VERSION}),
    )


def payload_sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def message_requires_ack(message_type: str) -> bool:
    if message_type in ACK_REQUIRED_MESSAGE_TYPES:
        return True
    if message_type in ACK_EXEMPT_MESSAGE_TYPES:
        return False
    return False


def ack_payload(*, session_id: str, acked_message_id: str, sender_role: str, receiver_role: str, acked_payload_sha256: str, sequence_or_epoch: int, status: str = "accepted") -> bytes:
    return _payload(
        {
            "ack_protocol_version": ACK_PROTOCOL_VERSION,
            "frame_type": "ACK",
            "session_id": session_id,
            "acked_message_id": acked_message_id,
            "sender_role": sender_role,
            "receiver_role": receiver_role,
            "acked_payload_sha256": acked_payload_sha256,
            "status": status,
            "sequence_or_epoch": sequence_or_epoch,
        }
    )


def parse_ack_payload(payload: bytes) -> dict[str, Any]:
    data = json.loads(payload.decode("utf-8"))
    if data.get("frame_type") != "ACK" or data.get("ack_protocol_version") != ACK_PROTOCOL_VERSION:
        raise ValueError("invalid ACK payload")
    return data


@dataclass
class PendingMessage:
    message_id: str
    session_id: str
    sender: str
    receiver: str
    message_type: str
    payload_sha256: str
    payload: bytes
    first_send_time: float
    last_send_time: float
    retry_count: int
    connection_epoch: int
    state: str = "pending"


@dataclass(frozen=True)
class ReceivedData:
    """Verified inbound data; ACK is deliberately deferred to the caller."""

    message: TransportMessage
    message_id: str
    payload_hash: str
    duplicate: bool
    connection_epoch: int
    actual_bytes_read: int


class ApplicationAckSession:
    """Production application-level ACK helper used by role TCP runtime.

    The helper is deliberately synchronous. A caller owns the only socket reader
    while it waits for ACK or data, preventing competing recv() calls.
    """

    def __init__(
        self,
        *,
        session_id: str,
        process_role: str,
        ack_timeout_seconds: float = 1.0,
        max_retries: int = 1,
        reconnect_attempt_limit: int = 1,
        pending_limit: int = 128,
        dedupe_limit: int = 512,
        fault_injection: dict[str, Any] | None = None,
        event_ledger: TransportEventLedger | None = None,
        application_payload_codec: str = "json",
    ) -> None:
        self.session_id = session_id
        self.process_role = process_role
        self.ack_timeout_seconds = ack_timeout_seconds
        self.max_retries = max_retries
        self.reconnect_attempt_limit = reconnect_attempt_limit
        self.pending_limit = pending_limit
        self.dedupe_limit = dedupe_limit
        self.fault_injection = fault_injection or {}
        self.pending: dict[str, PendingMessage] = {}
        self.dedupe: dict[tuple[str, str, str], str] = {}
        self.events: list[dict[str, Any]] = []
        self.ack_sent_count = 0
        self.ack_received_count = 0
        self.missing_ack_count = 0
        self.unexpected_ack_count = 0
        self.retry_trigger_count = 0
        self.retry_success_count = 0
        self.reconnect_trigger_count = 0
        self.reconnect_success_count = 0
        self.duplicate_data_message_count = 0
        self.duplicate_application_dispatch_count = 0
        self.application_dispatch: dict[str, int] = {}
        self.data_send_bytes = 0
        self.data_receive_bytes = 0
        self.ack_send_bytes = 0
        self.ack_receive_bytes = 0
        self.connection_epoch = 0
        self.event_ledger = event_ledger or TransportEventLedger()
        self.application_payload_codec = application_payload_codec

    def _event(self, **fields: Any) -> None:
        if "payload_hash" in fields:
            fields["payload_sha256"] = fields.pop("payload_hash")
        safe = {
            "event_schema_version": "m11.production_transport_event.v1",
            "transport_protocol_version": TRANSPORT_PROTOCOL_VERSION,
            "ack_protocol_version": ACK_PROTOCOL_VERSION,
            "session_id_hash": hashlib.sha256(self.session_id.encode("utf-8")).hexdigest(),
            "process_role": self.process_role,
            "monotonic_ns": time.monotonic_ns(),
            "module_qualified_name": PRODUCTION_ACK_MODULE,
            **fields,
        }
        if "message_id" in safe:
            safe["message_id_hash"] = hashlib.sha256(str(safe.pop("message_id")).encode("utf-8")).hexdigest()
        safe["event_source"] = "runtime"
        safe = self.event_ledger.append(safe)
        self.events.append(safe)

    def prepare_payload(self, message: TransportMessage) -> bytes:
        body = _decode_application_payload(message.payload, self.application_payload_codec)
        if isinstance(body, dict):
            body.setdefault("_ack", {})
            body["_ack"].update(
                {
                    "session_id": self.session_id,
                    "message_id": message.message_id,
                    "payload_sha256": payload_sha256(message.payload),
                    "ack_required": message_requires_ack(message.message_type),
                }
            )
            return _encode_application_payload(body, self.application_payload_codec)
        return message.payload

    def send_message(self, transport: TcpSocketTransport, message: TransportMessage, *, require_ack: bool | None = None, reconnect: Any | None = None) -> TransportMessage:
        require = message_requires_ack(message.message_type) if require_ack is None else require_ack
        payload = self.prepare_payload(message) if require else message.payload
        outbound = TransportMessage(message.message_id, message.message_type, message.sender_id, message.receiver_id, payload)
        if require:
            if len(self.pending) >= self.pending_limit:
                raise RuntimeError("pending table limit exceeded")
            now = time.monotonic()
            self.pending[message.message_id] = PendingMessage(message.message_id, self.session_id, message.sender_id, message.receiver_id, message.message_type, payload_sha256(message.payload), payload, now, now, 0, self.connection_epoch)
            self._event(event_type="pending_message_registered", message_id=message.message_id, payload_hash=payload_sha256(message.payload), sender_role=message.sender_id, receiver_role=message.receiver_id, logical_message_type=message.message_type, connection_epoch=self.connection_epoch, pending_state="registered", wire_byte_count=0)
        receipt = transport.send(outbound)
        if require:
            self.data_send_bytes += receipt.actual_bytes_written
            self._event(event_type="data_send_attempt", message_id=message.message_id, payload_hash=self.pending[message.message_id].payload_sha256, sender_role=message.sender_id, receiver_role=message.receiver_id, logical_message_type=message.message_type, connection_epoch=self.connection_epoch, send_attempt=1, retry_index=0, pending_state="awaiting_ack", socket_write_completed=True, wire_byte_count=receipt.actual_bytes_written)
            ack = self.receive_ack(transport, message.message_id, reconnect=reconnect)
            return ack
        return outbound

    def receive_ack(self, transport: TcpSocketTransport, message_id: str, reconnect: Any | None = None) -> TransportMessage:
        pending = self.pending.get(message_id)
        if pending is None:
            raise RuntimeError("unknown pending message")
        try:
            frame = transport.receive_frame()
        except (socket.timeout, ConnectionError, OSError) as exc:
            if not isinstance(exc, socket.timeout) and reconnect is not None:
                if self.reconnect_trigger_count >= self.reconnect_attempt_limit:
                    pending.state = "failed"
                    self.missing_ack_count += 1
                    raise
                self.reconnect_trigger_count += 1
                transport = reconnect()
                self.connection_epoch += 1
                pending.connection_epoch = self.connection_epoch
                self._event(event_type="connection_epoch_started", message_id=message_id, payload_hash=pending.payload_sha256, sender_role=pending.sender, receiver_role=pending.receiver, logical_message_type=pending.message_type, connection_epoch=self.connection_epoch, pending_state="resending", wire_byte_count=0)
                retry_msg = TransportMessage(pending.message_id, pending.message_type, pending.sender, pending.receiver, pending.payload)
                receipt = transport.send(retry_msg)
                pending.last_send_time = time.monotonic()
                self.data_send_bytes += receipt.actual_bytes_written
                self._event(event_type="pending_message_resent", message_id=message_id, payload_hash=pending.payload_sha256, sender_role=pending.sender, receiver_role=pending.receiver, logical_message_type=pending.message_type, connection_epoch=self.connection_epoch, send_attempt=pending.retry_count + 2, retry_index=pending.retry_count, pending_state="awaiting_ack", socket_write_completed=True, wire_byte_count=receipt.actual_bytes_written)
                frame = transport.receive_frame()
                self.reconnect_success_count += 1
            else:
                self.retry_trigger_count += 1
                if pending.retry_count >= self.max_retries:
                    pending.state = "failed"
                    self.missing_ack_count += 1
                    raise
                pending.retry_count += 1
                self._event(event_type="pending_message_retry_scheduled", message_id=message_id, payload_hash=pending.payload_sha256, sender_role=pending.sender, receiver_role=pending.receiver, logical_message_type=pending.message_type, connection_epoch=self.connection_epoch, retry_index=pending.retry_count, pending_state="retry_scheduled", wire_byte_count=0)
                retry_msg = TransportMessage(pending.message_id, pending.message_type, pending.sender, pending.receiver, pending.payload)
                receipt = transport.send(retry_msg)
                pending.last_send_time = time.monotonic()
                self.data_send_bytes += receipt.actual_bytes_written
                self._event(event_type="data_send_attempt", message_id=message_id, payload_hash=pending.payload_sha256, sender_role=pending.sender, receiver_role=pending.receiver, logical_message_type=pending.message_type, connection_epoch=self.connection_epoch, send_attempt=pending.retry_count + 1, retry_index=pending.retry_count, pending_state="awaiting_ack", socket_write_completed=True, wire_byte_count=receipt.actual_bytes_written)
                frame = transport.receive_frame()
                self.retry_success_count += 1
        msg = frame.message
        if msg.message_type != "ACK":
            raise RuntimeError(f"expected ACK, got {msg.message_type}")
        data = parse_ack_payload(msg.payload)
        if data.get("session_id") != self.session_id or data.get("acked_message_id") != message_id or data.get("acked_payload_sha256") != pending.payload_sha256:
            self.unexpected_ack_count += 1
            raise RuntimeError("ACK does not match pending message")
        self.ack_receive_bytes += frame.actual_bytes_read
        self.ack_received_count += 1
        self._event(event_type="ack_received", message_id=message_id, payload_hash=pending.payload_sha256, sender_role=str(data.get("sender_role")), receiver_role=str(data.get("receiver_role")), message_type="ACK", connection_epoch=self.connection_epoch, retry_index=pending.retry_count, byte_count=frame.actual_bytes_read)
        pending.state = "acked"
        self._event(event_type="pending_message_acked", message_id=message_id, payload_hash=pending.payload_sha256, sender_role=pending.sender, receiver_role=pending.receiver, logical_message_type=pending.message_type, connection_epoch=self.connection_epoch, pending_state="acked", wire_byte_count=0)
        self.pending.pop(message_id, None)
        return msg

    def receive_data(self, transport: TcpSocketTransport) -> ReceivedData:
        frame = transport.receive_frame()
        msg = frame.message
        if msg.message_type == "ACK":
            raise RuntimeError("ACK-of-ACK is prohibited")
        if not message_requires_ack(msg.message_type):
            return ReceivedData(msg, msg.message_id, payload_sha256(msg.payload), False, self.connection_epoch, frame.actual_bytes_read)
        self.data_receive_bytes += frame.actual_bytes_read
        body = _decode_application_payload(msg.payload, self.application_payload_codec)
        meta = body.get("_ack", {})
        message_id = str(meta.get("message_id") or msg.message_id)
        ph = str(meta.get("payload_sha256") or payload_sha256(msg.payload))
        key = (self.session_id, msg.sender_id, message_id)
        duplicate = key in self.dedupe
        self._event(event_type="data_frame_received", message_id=message_id, payload_hash=ph, sender_role=msg.sender_id, receiver_role=msg.receiver_id, logical_message_type=msg.message_type, connection_epoch=self.connection_epoch, is_duplicate=duplicate, wire_byte_count=frame.actual_bytes_read)
        if duplicate:
            self.duplicate_data_message_count += 1
            self._event(event_type="data_frame_duplicate_seen", message_id=message_id, payload_hash=ph, sender_role=msg.sender_id, receiver_role=msg.receiver_id, logical_message_type=msg.message_type, connection_epoch=self.connection_epoch, is_duplicate=True, wire_byte_count=0)
            self._event(event_type="dedupe_hit", message_id=message_id, payload_hash=ph, sender_role=msg.sender_id, receiver_role=msg.receiver_id, logical_message_type=msg.message_type, connection_epoch=self.connection_epoch, is_duplicate=True, wire_byte_count=0)
        else:
            if len(self.dedupe) >= self.dedupe_limit:
                self.dedupe.pop(next(iter(self.dedupe)))
            self.dedupe[key] = ph
            self._event(event_type="data_frame_first_seen", message_id=message_id, payload_hash=ph, sender_role=msg.sender_id, receiver_role=msg.receiver_id, logical_message_type=msg.message_type, connection_epoch=self.connection_epoch, is_duplicate=False, wire_byte_count=0)
        return ReceivedData(msg, message_id, ph, duplicate, self.connection_epoch, frame.actual_bytes_read)

    def dispatch_started(self, received: ReceivedData) -> None:
        count = self.application_dispatch.get(received.message_id, 0) + 1
        self.application_dispatch[received.message_id] = count
        if count > 1:
            self.duplicate_application_dispatch_count += 1
        self._event(event_type="application_dispatch_started", message_id=received.message_id, payload_hash=received.payload_hash, sender_role=received.message.sender_id, receiver_role=received.message.receiver_id, logical_message_type=received.message.message_type, connection_epoch=received.connection_epoch, dispatch_index=count, is_duplicate=received.duplicate, wire_byte_count=0)

    def dispatch_completed(self, received: ReceivedData) -> None:
        self._event(event_type="application_dispatch_completed", message_id=received.message_id, payload_hash=received.payload_hash, sender_role=received.message.sender_id, receiver_role=received.message.receiver_id, logical_message_type=received.message.message_type, connection_epoch=received.connection_epoch, dispatch_index=self.application_dispatch[received.message_id], is_duplicate=received.duplicate, wire_byte_count=0)

    def acknowledge_after_dispatch(self, transport: TcpSocketTransport, received: ReceivedData) -> bool:
        msg, message_id, ph = received.message, received.message_id, received.payload_hash
        if self.fault_injection.get("suppress_first_ack_for") == message_id and not self.fault_injection.get("_suppressed"):
            self.fault_injection["_suppressed"] = True
            self._event(event_type="ack_suppressed_by_fault", message_id=message_id, payload_hash=ph, sender_role=msg.receiver_id, receiver_role=msg.sender_id, logical_message_type=msg.message_type, connection_epoch=self.connection_epoch, fault_scenario_id="retry", wire_byte_count=0)
            return False
        if self.fault_injection.get("close_before_ack_for") == message_id and not self.fault_injection.get("_closed"):
            self.fault_injection["_closed"] = True
            self._event(event_type="connection_closed_by_fault_before_ack", message_id=message_id, payload_hash=ph, sender_role=msg.receiver_id, receiver_role=msg.sender_id, logical_message_type=msg.message_type, connection_epoch=self.connection_epoch, fault_scenario_id="reconnect", wire_byte_count=0)
            self._event(event_type="connection_closed", message_id=message_id, payload_hash=ph, sender_role=msg.receiver_id, receiver_role=msg.sender_id, logical_message_type=msg.message_type, connection_epoch=self.connection_epoch, fault_scenario_id="reconnect", close_reason="fault_before_ack", wire_byte_count=0)
            transport.close(); raise ConnectionError("deterministic close before ACK")
        ack = TransportMessage(
            f"ack-{message_id}",
            "ACK",
            msg.receiver_id,
            msg.sender_id,
            ack_payload(session_id=self.session_id, acked_message_id=message_id, sender_role=msg.receiver_id, receiver_role=msg.sender_id, acked_payload_sha256=ph, sequence_or_epoch=self.connection_epoch),
        )
        self._event(event_type="ack_send_attempt", message_id=message_id, payload_hash=ph, sender_role=msg.receiver_id, receiver_role=msg.sender_id, logical_message_type="ACK", connection_epoch=self.connection_epoch, wire_byte_count=0)
        receipt = transport.send(ack)
        self.ack_send_bytes += receipt.actual_bytes_written
        self.ack_sent_count += 1
        self._event(event_type="ack_send_completed", message_id=message_id, payload_hash=ph, sender_role=msg.receiver_id, receiver_role=msg.sender_id, logical_message_type="ACK", connection_epoch=self.connection_epoch, socket_write_completed=True, wire_byte_count=receipt.actual_bytes_written)
        return True

    def receive_data_and_ack(self, transport: TcpSocketTransport) -> tuple[TransportMessage, bool]:
        received = self.receive_data(transport)
        self.dispatch_started(received)
        self.dispatch_completed(received)
        self.acknowledge_after_dispatch(transport, received)
        return received.message, received.duplicate

    def summary(self) -> dict[str, Any]:
        required = self.ack_sent_count if self.process_role.startswith("worker") else self.ack_received_count + len(self.pending)
        return {
            "process_role": self.process_role,
            "transport_protocol_version": TRANSPORT_PROTOCOL_VERSION,
            "ack_protocol_version": ACK_PROTOCOL_VERSION,
            "ack_required_message_count": required,
            "ack_sent_count": self.ack_sent_count,
            "ack_received_count": self.ack_received_count,
            "ack_count": self.ack_received_count,
            "missing_ack_count": self.missing_ack_count + sum(1 for item in self.pending.values() if item.state != "acked"),
            "unexpected_ack_count": self.unexpected_ack_count,
            "retry_trigger_count": self.retry_trigger_count,
            "retry_success_count": self.retry_success_count,
            "reconnect_trigger_count": self.reconnect_trigger_count,
            "reconnect_success_count": self.reconnect_success_count,
            "duplicate_data_message_count": self.duplicate_data_message_count,
            "duplicate_application_dispatch_count": self.duplicate_application_dispatch_count,
            "application_dispatch_by_message": dict(self.application_dispatch),
            "data_send_bytes": self.data_send_bytes,
            "data_receive_bytes": self.data_receive_bytes,
            "ack_send_bytes": self.ack_send_bytes,
            "ack_receive_bytes": self.ack_receive_bytes,
            "events": self.events,
            "event_hash": hashlib.sha256(json.dumps(self.events, sort_keys=True, default=str).encode("utf-8")).hexdigest(),
        }


@dataclass
class _AckStats:
    data_sends: int = 0
    ack_required_ids: list[str] = field(default_factory=list)
    ack_sent_ids: list[str] = field(default_factory=list)
    ack_received_ids: list[str] = field(default_factory=list)
    received_ids: list[str] = field(default_factory=list)
    client_data_send_bytes: int = 0
    server_data_receive_bytes: int = 0
    server_ack_send_bytes: int = 0
    client_ack_receive_bytes: int = 0
    ack_timeout_count: int = 0
    retry_trigger_count: int = 0
    retry_success_count: int = 0
    reconnect_trigger_count: int = 0
    reconnect_success_count: int = 0
    duplicate_delivery_count: int = 0
    applied_message_ids: set[str] = field(default_factory=set)

    def require(self, app_message_id: str) -> None:
        if app_message_id not in self.ack_required_ids:
            self.ack_required_ids.append(app_message_id)

    def receive_data(self, app_message_id: str) -> bool:
        self.received_ids.append(app_message_id)
        duplicate = app_message_id in self.applied_message_ids
        if duplicate:
            self.duplicate_delivery_count += 1
        else:
            self.applied_message_ids.add(app_message_id)
        return duplicate


def _data_message(app_message_id: str, scenario: str) -> TransportMessage:
    return TransportMessage(
        app_message_id,
        "ACTION",
        "client",
        "server",
        _payload({"app_message_id": app_message_id, "scenario": scenario, "ack_required": True}),
    )


def _read_app_id(message: TransportMessage) -> str:
    body = json.loads(message.payload.decode("utf-8"))
    return str(body["app_message_id"])


def _read_ack_for(message: TransportMessage) -> str:
    body = json.loads(message.payload.decode("utf-8"))
    return str(body["ack_for"])


def _open_pair() -> tuple[TcpSocketTransport, TcpSocketTransport]:
    return TcpSocketTransport.loopback_pair(timeout=0.2)


def _send_data(client: TcpSocketTransport, app_message_id: str, scenario: str, stats: _AckStats) -> None:
    stats.require(app_message_id)
    receipt = client.send(_data_message(app_message_id, scenario))
    stats.data_sends += 1
    stats.client_data_send_bytes += receipt.actual_bytes_written


def _server_receive(server: TcpSocketTransport, stats: _AckStats) -> str:
    received = server.receive_frame()
    app_message_id = _read_app_id(received.message)
    stats.server_data_receive_bytes += received.actual_bytes_read
    stats.receive_data(app_message_id)
    return app_message_id


def _server_ack(server: TcpSocketTransport, app_message_id: str, stats: _AckStats) -> None:
    receipt = server.send(_ack_message(app_message_id))
    stats.server_ack_send_bytes += receipt.actual_bytes_written
    stats.ack_sent_ids.append(app_message_id)


def _client_receive_ack(client: TcpSocketTransport, expected_app_message_id: str, stats: _AckStats) -> None:
    received = client.receive_frame()
    if received.message.message_type != "ACK":
        raise RuntimeError(f"expected ACK, got {received.message.message_type}")
    ack_for = _read_ack_for(received.message)
    if ack_for != expected_app_message_id:
        raise RuntimeError(f"ACK mismatch: expected {expected_app_message_id}, got {ack_for}")
    stats.client_ack_receive_bytes += received.actual_bytes_read
    stats.ack_received_ids.append(ack_for)


def _normal_ack(stats: _AckStats) -> None:
    client, server = _open_pair()
    try:
        app_id = "normal-ack-1"
        _send_data(client, app_id, "normal_ack", stats)
        received_id = _server_receive(server, stats)
        _server_ack(server, received_id, stats)
        _client_receive_ack(client, app_id, stats)
    finally:
        client.close()
        server.close()


def _retry_ack(stats: _AckStats) -> None:
    client, server = _open_pair()
    try:
        app_id = "retry-ack-1"
        _send_data(client, app_id, "retry_first_suppressed_ack", stats)
        received_id = _server_receive(server, stats)
        if received_id != app_id:
            raise RuntimeError("retry scenario received unexpected message")
        try:
            client.receive_frame()
            raise RuntimeError("retry scenario unexpectedly received first ACK")
        except socket.timeout:
            stats.ack_timeout_count += 1
            stats.retry_trigger_count += 1
        _send_data(client, app_id, "retry_resend_same_message_id", stats)
        duplicate_id = _server_receive(server, stats)
        if duplicate_id != app_id:
            raise RuntimeError("retry duplicate received unexpected message")
        _server_ack(server, duplicate_id, stats)
        _client_receive_ack(client, app_id, stats)
        stats.retry_success_count += 1
    finally:
        client.close()
        server.close()


def _reconnect_ack(stats: _AckStats) -> None:
    app_id = "reconnect-ack-1"
    client, server = _open_pair()
    try:
        _send_data(client, app_id, "reconnect_before_ack", stats)
        received_id = _server_receive(server, stats)
        if received_id != app_id:
            raise RuntimeError("reconnect scenario received unexpected message")
        stats.reconnect_trigger_count += 1
    finally:
        client.close()
        server.close()
    client2, server2 = _open_pair()
    try:
        _send_data(client2, app_id, "reconnect_resend_unacked_message", stats)
        duplicate_id = _server_receive(server2, stats)
        if duplicate_id != app_id:
            raise RuntimeError("reconnect duplicate received unexpected message")
        _server_ack(server2, duplicate_id, stats)
        _client_receive_ack(client2, app_id, stats)
        stats.reconnect_success_count += 1
    finally:
        client2.close()
        server2.close()


def run_application_ack_gate() -> dict[str, Any]:
    """Run deterministic AF_INET application-layer ACK, retry, and reconnect scenarios.

    This gate intentionally uses real TcpSocketTransport socket send/recv paths.
    ACKs are explicit MessageType.ACK frames and are not TCP kernel ACKs.
    """

    start = utc_now()
    stats = _AckStats()
    exit_code = 0
    error: str | None = None
    try:
        _normal_ack(stats)
        _retry_ack(stats)
        _reconnect_ack(stats)
    except Exception as exc:  # pragma: no cover - surfaced in evidence
        exit_code = 1
        error = type(exc).__name__ + ":" + str(exc)
    end = utc_now()

    required = set(stats.ack_required_ids)
    sent = set(stats.ack_sent_ids)
    received = set(stats.ack_received_ids)
    missing = sorted(required - received)
    unexpected = sorted(received - required)
    duplicate_ack_count = max(0, len(stats.ack_received_ids) - len(received))
    data_ratio = 1.0 if stats.client_data_send_bytes == stats.server_data_receive_bytes and stats.client_data_send_bytes > 0 else 0.0
    ack_ratio = 1.0 if stats.server_ack_send_bytes == stats.client_ack_receive_bytes and stats.server_ack_send_bytes > 0 else 0.0
    valid = (
        exit_code == 0
        and len(required) > 0
        and sent == required
        and received == required
        and not missing
        and not unexpected
        and stats.retry_trigger_count >= 1
        and stats.retry_success_count >= 1
        and stats.reconnect_trigger_count >= 1
        and stats.reconnect_success_count >= 1
        and data_ratio == 1.0
        and ack_ratio == 1.0
    )
    return {
        "status": "verified_gate_evidence" if valid else "failed",
        "socket_family": "AF_INET",
        "transport_protocol_version": TRANSPORT_PROTOCOL_VERSION,
        "ack_protocol_version": ACK_PROTOCOL_VERSION,
        "message_count": stats.data_sends + len(stats.ack_sent_ids),
        "data_message_count": stats.data_sends,
        "ack_required_message_count": len(required),
        "ack_sent_count": len(stats.ack_sent_ids),
        "ack_received_count": len(stats.ack_received_ids),
        "ack_count": len(stats.ack_received_ids),
        "missing_ack_count": len(missing),
        "duplicate_ack_count": duplicate_ack_count,
        "unexpected_ack_count": len(unexpected),
        "ack_timeout_count": stats.ack_timeout_count,
        "retry_trigger_count": stats.retry_trigger_count,
        "retry_success_count": stats.retry_success_count,
        "reconnect_trigger_count": stats.reconnect_trigger_count,
        "reconnect_success_count": stats.reconnect_success_count,
        "acked_message_ids_sha256": _hash_values(stats.ack_received_ids),
        "sent_message_ids_sha256": _hash_values(stats.ack_required_ids),
        "received_message_ids_sha256": _hash_values(stats.received_ids),
        "client_data_send_bytes": stats.client_data_send_bytes,
        "server_data_receive_bytes": stats.server_data_receive_bytes,
        "server_ack_send_bytes": stats.server_ack_send_bytes,
        "client_ack_receive_bytes": stats.client_ack_receive_bytes,
        "total_actual_send_bytes": stats.client_data_send_bytes + stats.server_ack_send_bytes,
        "total_actual_receive_bytes": stats.server_data_receive_bytes + stats.client_ack_receive_bytes,
        "data_byte_match_ratio": data_ratio,
        "ack_byte_match_ratio": ack_ratio,
        "all_required_messages_acked": not missing and received == required,
        "duplicate_delivery_count": stats.duplicate_delivery_count,
        "sender_pid": os.getpid(),
        "receiver_pid": os.getpid(),
        "start_time": start,
        "end_time": end,
        "exit_code": exit_code,
        **({"error": error} if error else {}),
    }
