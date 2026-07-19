from protocol.transport.base import TransportMessage
from protocol.transport.tcp_socket import TcpSocketTransport


def test_retry_frame_is_real_socket_write():
    client, server = TcpSocketTransport.loopback_pair()
    try:
        receipt = client.send(TransportMessage("retry-1", "RETRY", "broker", "planner", b"{}"))
        received = server.receive_frame()
        assert received.message.message_type == "RETRY"
        assert receipt.actual_bytes_written == received.actual_bytes_read
    finally:
        client.close()
        server.close()

