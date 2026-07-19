from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from protocol.transport.base import TransportMessage
from protocol.transport.tcp_socket import TcpSocketTransport


def main() -> int:
    client, server = TcpSocketTransport.loopback_pair()
    try:
        payloads = [b"hello", b"x" * 2048]
        checks = []
        for index, payload in enumerate(payloads, 1):
            receipt = client.send(TransportMessage(f"m{index}", "ACTION", "Planner", "Solver", payload))
            received = server.receive_frame()
            checks.append(
                {
                    "message_id": f"m{index}",
                    "sender_actual_bytes_written": receipt.actual_bytes_written,
                    "receiver_actual_bytes_read": received.actual_bytes_read,
                    "match": receipt.actual_bytes_written == received.actual_bytes_read,
                    "send_call_count": receipt.send_call_count,
                    "recv_call_count": received.recv_call_count,
                }
            )
        result = {"valid": all(item["match"] for item in checks), "transport": "tcp_socket", "checks": checks}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["valid"] else 1
    finally:
        client.close()
        server.close()


if __name__ == "__main__":
    raise SystemExit(main())
