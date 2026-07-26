from __future__ import annotations

import os
import socket
from dataclasses import dataclass

from protocol.transport.base import TransportMessage
from protocol.transport.frame import Frame, HEADER, HEADER_BYTES, MessageType
from protocol.transport.receipt import TransportReceipt, utc_now


def read_exact(sock: socket.socket, size: int) -> tuple[bytes, int]:
    chunks: list[bytes] = []
    received = 0
    calls = 0
    while received < size:
        chunk = sock.recv(size - received)
        calls += 1
        if not chunk:
            raise ConnectionError("socket closed during read_exact")
        chunks.append(chunk)
        received += len(chunk)
    return b"".join(chunks), calls


@dataclass
class ReceivedFrame:
    message: TransportMessage
    actual_bytes_read: int
    recv_call_count: int


class TcpSocketTransport:
    """AF_INET loopback transport with actual socket.send/recv byte accounting."""

    name = "tcp_socket"

    def __init__(self, sock: socket.socket, *, connection_id: str, peer_pid: int | None = None) -> None:
        self.sock = sock
        self.connection_id = connection_id
        self.peer_pid = peer_pid
        self.receipts: list[TransportReceipt] = []
        # Receive receipts are deliberately distinct from send receipts.  A
        # frame is charged exactly once at its sender; the matching receive
        # record exists solely for end-to-end accounting reconciliation.
        self.receive_receipts: list[dict[str, object]] = []
        self._send_counter = 0

    @classmethod
    def loopback_pair(cls, timeout: float = 3.0) -> tuple["TcpSocketTransport", "TcpSocketTransport"]:
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        host, port = server.getsockname()
        client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client.settimeout(timeout)
        server.settimeout(timeout)
        client.connect((host, port))
        accepted, _ = server.accept()
        server.close()
        accepted.settimeout(timeout)
        return cls(client, connection_id=f"tcp-client-{port}"), cls(accepted, connection_id=f"tcp-server-{port}", peer_pid=os.getpid())

    def send(self, message: TransportMessage) -> TransportReceipt:
        self._send_counter += 1
        started = utc_now()
        frame = Frame(
            MessageType[message.message_type],
            sequence_id=1,
            message_id_int=self._send_counter,
            sender_id=message.sender_id.encode("ascii", "ignore")[:16],
            receiver_id=message.receiver_id.encode("ascii", "ignore")[:16],
            payload=message.payload,
        )
        encoded = frame.encode()
        total = 0
        calls = 0
        view = memoryview(encoded)
        while total < len(encoded):
            written = self.sock.send(view[total:])
            calls += 1
            if written <= 0:
                raise ConnectionError("socket send returned zero")
            total += written
        finished = utc_now()
        receipt = TransportReceipt(
            self.name,
            self.connection_id,
            message.message_id,
            message.message_type,
            1,
            HEADER_BYTES,
            len(message.payload),
            total,
            ack_bytes=0,
            retry_bytes=0,
            timestamp=finished,
            success=True,
            sender_pid=os.getpid(),
            receiver_pid=self.peer_pid,
            send_call_count=calls,
            actual_bytes_written=total,
            data_frame_bytes_written=total if message.message_type in {"ACTION", "STATE", "MEMORY", "ERROR"} else 0,
            hello_frame_bytes_written=total if message.message_type in {"HELLO", "HELLO_ACK"} else 0,
            registration_frame_bytes_written=total if message.message_type in {"CAPABILITY_REGISTRATION", "REGISTRATION_ACK"} else 0,
            shutdown_frame_bytes_written=total if message.message_type in {"SHUTDOWN", "SHUTDOWN_ACK"} else 0,
            total_application_bytes_written=total,
            send_started_at=started,
            send_finished_at=finished,
        )
        self.receipts.append(receipt)
        return receipt

    def receive_frame(self) -> ReceivedFrame:
        header, header_calls = read_exact(self.sock, HEADER.size)
        unpacked = HEADER.unpack(header)
        payload_length = unpacked[-2]
        payload, payload_calls = read_exact(self.sock, payload_length)
        frame = Frame.decode(header + payload)
        message = TransportMessage(
            str(frame.message_id_int),
            MessageType(frame.message_type).name,
            frame.sender_id.decode("ascii", "ignore"),
            frame.receiver_id.decode("ascii", "ignore"),
            frame.payload,
        )
        actual = len(header) + len(payload)
        self.receive_receipts.append(
            {
                "receipt_direction": "receive",
                "transport_name": self.name,
                "connection_id": self.connection_id,
                "message_id": message.message_id,
                "message_type": message.message_type,
                "frame_header_bytes": HEADER_BYTES,
                "payload_bytes": len(payload),
                "actual_bytes_read": actual,
                "recv_call_count": header_calls + payload_calls,
                "receiver_pid": os.getpid(),
                "sender_pid": self.peer_pid,
            }
        )
        return ReceivedFrame(message, actual, header_calls + payload_calls)

    def receive(self) -> TransportMessage | None:
        return self.receive_frame().message

    def close(self) -> None:
        self.sock.close()
