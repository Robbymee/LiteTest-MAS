from __future__ import annotations

import hashlib
import json
import os
import socket
from dataclasses import dataclass, field
from typing import Any

from protocol.transport.base import TransportMessage
from protocol.transport.tcp_socket import TcpSocketTransport
from protocol.transport.receipt import utc_now


ACK_PROTOCOL_VERSION = "m11.application_ack.v1"
TRANSPORT_PROTOCOL_VERSION = "m11.tcp_frame.v1"


def _payload(value: dict[str, Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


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
