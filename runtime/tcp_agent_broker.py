from __future__ import annotations

import json
import socket
from multiprocessing import Pipe, Process
from typing import Any
from pathlib import Path

from protocol.transport.base import TransportMessage
from protocol.transport.application_ack import ApplicationAckSession, message_requires_ack
from protocol.transport.transport_event_ledger import TransportEventLedger
from protocol.transport.tcp_socket import TcpSocketTransport
from runtime.tcp_agent_worker import tcp_agent_worker_main


def _json_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")


def _from_json(payload: bytes) -> dict[str, Any]:
    return json.loads(payload.decode("utf-8"))


def _encode_body(value: dict[str, Any], codec: str) -> bytes:
    if codec == "json":
        return _json_bytes(value)
    if codec == "canonical_cbor":
        from protocol.codec.canonical_cbor import CanonicalCborCodec
        return CanonicalCborCodec().encode(value)
    raise ValueError(f"unsupported payload codec: {codec}")


def _decode_body(payload: bytes, codec: str) -> dict[str, Any]:
    if codec == "json":
        return _from_json(payload)
    if codec == "canonical_cbor":
        from protocol.codec.canonical_cbor import CanonicalCborCodec
        value = CanonicalCborCodec().decode(payload)
        if not isinstance(value, dict):
            raise ValueError("canonical CBOR body must decode to an object")
        return value
    raise ValueError(f"unsupported payload codec: {codec}")


class TcpAgentBroker:
    """Broker that routes role messages through TCP and never calls provider."""

    def __init__(self, backend_factory: Any, *, timeout: float = 10.0, ack_enabled: bool = True, fault_injection: dict[str, Any] | None = None, event_ledger_paths: dict[str, dict[str, str]] | None = None, provider_endpoint_logical_name: str = "mock-provider", action_payload_codec: str = "json") -> None:
        self.backend_factory = backend_factory
        self.timeout = timeout
        self.ack_enabled = ack_enabled
        self.fault_injection = fault_injection or {}
        self.workers: dict[str, dict[str, Any]] = {}
        self.provider_request_count = 0
        self.route_trace: list[dict[str, Any]] = []
        self.receipts: list[dict[str, Any]] = []
        self.ack_sessions: dict[str, ApplicationAckSession] = {}
        self.event_ledger_paths = event_ledger_paths or {}
        self.provider_endpoint_logical_name = provider_endpoint_logical_name
        self.action_payload_codec = action_payload_codec

    def start_worker(self, role: str) -> int:
        parent, child = Pipe()
        worker_faults = self.fault_injection.get("workers", {}).get(role, {})
        paths = self.event_ledger_paths.get(role, {})
        proc = Process(target=tcp_agent_worker_main, args=(role, role.lower(), child, self.backend_factory, self.provider_endpoint_logical_name, self.ack_enabled, worker_faults, paths.get("receiver"), self.action_payload_codec), daemon=True)
        proc.start()
        ready = parent.recv()
        if ready.get("type") != "listening":
            raise RuntimeError(f"worker {role} failed to report listening state")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        sock.connect(("127.0.0.1", int(ready["port"])))
        transport = TcpSocketTransport(sock, connection_id=f"broker-{role}-{ready['port']}", peer_pid=int(ready["pid"]))
        self.workers[role] = {"process": proc, "control": parent, "transport": transport, "pid": int(ready["pid"]), "port": int(ready["port"]), "epoch": 0}
        self.ack_sessions[role] = ApplicationAckSession(session_id=f"m11-production-{role}", process_role="broker", fault_injection=self.fault_injection.get("broker", {}), event_ledger=TransportEventLedger(Path(paths["sender"])) if paths.get("sender") else None, application_payload_codec=self.action_payload_codec)
        session = self.ack_sessions[role]
        session._event(event_type="connection_opened", sender_role="broker", receiver_role=role.lower(), connection_epoch=0, fault_scenario_id="none", wire_byte_count=0)
        session._event(event_type="connection_epoch_started", sender_role="broker", receiver_role=role.lower(), connection_epoch=0, fault_scenario_id="none", wire_byte_count=0)
        self._send_and_receive(role, "HELLO", {"role": role, "agent_id": role.lower()})
        self._send_and_receive(role, "CAPABILITY_REGISTRATION", {"role": role, "capabilities": ["llm_generate"]})
        return int(ready["pid"])

    def _reconnect_worker(self, role: str) -> TcpSocketTransport:
        worker = self.workers[role]
        try:
            worker["transport"].close()
            self.ack_sessions[role]._event(event_type="connection_closed", sender_role="broker", receiver_role=role.lower(), connection_epoch=int(worker["epoch"]), close_reason="replacement_connection", wire_byte_count=0)
        except OSError:
            pass
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        sock.connect(("127.0.0.1", int(worker["port"])))
        worker["epoch"] = int(worker.get("epoch", 0)) + 1
        transport = TcpSocketTransport(sock, connection_id=f"broker-{role}-{worker['port']}-epoch-{worker['epoch']}", peer_pid=int(worker["pid"]))
        worker["transport"] = transport
        session = self.ack_sessions[role]
        session._event(event_type="connection_opened", sender_role="broker", receiver_role=role.lower(), connection_epoch=worker["epoch"], fault_scenario_id="reconnect", wire_byte_count=0)
        return transport

    def _send_and_receive(self, role: str, message_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        worker = self.workers[role]
        transport: TcpSocketTransport = worker["transport"]
        ack_session = self.ack_sessions[role]
        message_id = f"broker-{role}-{len(self.route_trace) + 1}"
        codec = self.action_payload_codec if message_type in {"ACTION", "STATE", "MEMORY"} else "json"
        outbound = TransportMessage(message_id, message_type, "broker", role.lower(), _encode_body(payload, codec))
        receipt = transport.send(outbound) if not (self.ack_enabled and message_requires_ack(message_type)) else None
        if self.ack_enabled and message_requires_ack(message_type):
            ack_session.send_message(transport, outbound, reconnect=lambda: self._reconnect_worker(role))
            transport = worker["transport"]
            receipt = transport.receipts[-1]
        received = transport.receive_frame()
        if self.ack_enabled and message_requires_ack(received.message.message_type):
            ack_session.data_receive_bytes += received.actual_bytes_read
            body = _decode_body(received.message.payload, self.action_payload_codec)
            meta = body.get("_ack", {}) if isinstance(body, dict) else {}
            response_id = str(meta.get("message_id") or received.message.message_id)
            ph = str(meta.get("payload_sha256") or "")
            from protocol.transport.application_ack import ack_payload
            ack_receipt = transport.send(
                TransportMessage(
                    f"ack-{response_id}",
                    "ACK",
                    "broker",
                    role.lower(),
                    ack_payload(session_id=f"m11-production-{role}", acked_message_id=response_id, sender_role="broker", receiver_role=role.lower(), acked_payload_sha256=ph, sequence_or_epoch=0),
                )
            )
            ack_session.ack_send_bytes += ack_receipt.actual_bytes_written
            ack_session.ack_sent_count += 1
        self.receipts.append({**receipt.as_dict(), "receiver_actual_bytes_read": received.actual_bytes_read})
        response_codec = self.action_payload_codec if received.message.message_type in {"ACTION", "STATE", "MEMORY"} else "json"
        response = _decode_body(received.message.payload, response_codec)
        self.route_trace.append(
            {
                "role": role,
                "sent_message_id": message_id,
                "sent_type": message_type,
                "received_message_id": received.message.message_id,
                "received_type": received.message.message_type,
                "sender_bytes": receipt.actual_bytes_written,
                "receiver_bytes": received.actual_bytes_read,
                "byte_match": receipt.actual_bytes_written == receipt.total_bytes_written,
            }
        )
        return response

    def request(self, role: str, prompt: str, **fields: Any) -> dict[str, Any]:
        return self._send_and_receive(role, "ACTION", {"prompt": prompt, **fields})

    def shutdown(self) -> dict[str, Any]:
        worker_receipts: list[dict[str, Any]] = []
        worker_ack_summaries: list[dict[str, Any]] = []
        broker_transport_receipts: list[dict[str, Any]] = []
        for role, worker in list(self.workers.items()):
            try:
                self._send_and_receive(role, "SHUTDOWN", {"role": role})
            finally:
                proc: Process = worker["process"]
                control = worker["control"]
                proc.join(timeout=3)
                try:
                    while control.poll():
                        msg = control.recv()
                        if msg.get("type") == "exited":
                            worker_receipts.extend(msg.get("receipts", []))
                            if msg.get("ack_summary"):
                                worker_ack_summaries.append(msg.get("ack_summary"))
                except (BrokenPipeError, EOFError, OSError):
                    pass
                worker["transport"].close()
                self.ack_sessions[role]._event(event_type="connection_closed", sender_role="broker", receiver_role=role.lower(), connection_epoch=int(worker["epoch"]), close_reason="normal_shutdown", wire_byte_count=0)
                control.close()
                broker_transport_receipts.extend({**item.as_dict(), "receipt_direction": "send"} for item in worker["transport"].receipts)
                broker_transport_receipts.extend(worker["transport"].receive_receipts)
        return {"worker_receipts": worker_receipts, "broker_receipts": self.receipts, "broker_transport_receipts": broker_transport_receipts, "worker_ack_summaries": worker_ack_summaries, "broker_ack_summaries": {role: s.summary() for role, s in self.ack_sessions.items()}}
