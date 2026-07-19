from __future__ import annotations

import json
import socket
from multiprocessing import Pipe, Process
from typing import Any

from protocol.transport.base import TransportMessage
from protocol.transport.tcp_socket import TcpSocketTransport
from runtime.tcp_agent_worker import tcp_agent_worker_main


def _json_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")


def _from_json(payload: bytes) -> dict[str, Any]:
    return json.loads(payload.decode("utf-8"))


class TcpAgentBroker:
    """Broker that routes role messages through TCP and never calls provider."""

    def __init__(self, backend_factory: Any, *, timeout: float = 10.0) -> None:
        self.backend_factory = backend_factory
        self.timeout = timeout
        self.workers: dict[str, dict[str, Any]] = {}
        self.provider_request_count = 0
        self.route_trace: list[dict[str, Any]] = []
        self.receipts: list[dict[str, Any]] = []

    def start_worker(self, role: str) -> int:
        parent, child = Pipe()
        proc = Process(target=tcp_agent_worker_main, args=(role, role.lower(), child, self.backend_factory), daemon=True)
        proc.start()
        ready = parent.recv()
        if ready.get("type") != "listening":
            raise RuntimeError(f"worker {role} failed to report listening state")
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        sock.connect(("127.0.0.1", int(ready["port"])))
        transport = TcpSocketTransport(sock, connection_id=f"broker-{role}-{ready['port']}", peer_pid=int(ready["pid"]))
        self.workers[role] = {"process": proc, "control": parent, "transport": transport, "pid": int(ready["pid"])}
        self._send_and_receive(role, "HELLO", {"role": role, "agent_id": role.lower()})
        self._send_and_receive(role, "CAPABILITY_REGISTRATION", {"role": role, "capabilities": ["llm_generate"]})
        return int(ready["pid"])

    def _send_and_receive(self, role: str, message_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        worker = self.workers[role]
        transport: TcpSocketTransport = worker["transport"]
        message_id = f"broker-{role}-{len(self.route_trace) + 1}"
        receipt = transport.send(TransportMessage(message_id, message_type, "broker", role.lower(), _json_bytes(payload)))
        received = transport.receive_frame()
        self.receipts.append({**receipt.as_dict(), "receiver_actual_bytes_read": received.actual_bytes_read})
        response = _from_json(received.message.payload)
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
                except (BrokenPipeError, EOFError, OSError):
                    pass
                worker["transport"].close()
                control.close()
        return {"worker_receipts": worker_receipts, "broker_receipts": self.receipts}
