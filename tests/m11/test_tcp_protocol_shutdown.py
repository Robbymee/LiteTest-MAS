from protocol.transport.base import TransportMessage
from protocol.transport.tcp_socket import TcpSocketTransport


def test_shutdown_frame_is_real_socket_write():
    client, server = TcpSocketTransport.loopback_pair()
    try:
        receipt = client.send(TransportMessage("shutdown", "SHUTDOWN", "broker", "planner", b"{}"))
        received = server.receive_frame()
        assert received.message.message_type == "SHUTDOWN"
        assert receipt.shutdown_frame_bytes_written == receipt.actual_bytes_written
    finally:
        client.close()
        server.close()
