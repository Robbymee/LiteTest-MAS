from protocol.transport.base import TransportMessage
from protocol.transport.tcp_socket import TcpSocketTransport


def test_ack_is_real_frame_and_counted():
    client, server = TcpSocketTransport.loopback_pair()
    try:
        client.send(TransportMessage("hello", "HELLO", "broker", "planner", b"{}"))
        server.receive_frame()
        ack = server.send(TransportMessage("hello-ack", "HELLO_ACK", "planner", "broker", b"{}"))
        received_ack = client.receive_frame()
        assert received_ack.message.message_type == "HELLO_ACK"
        assert ack.hello_frame_bytes_written == ack.actual_bytes_written
    finally:
        client.close()
        server.close()

