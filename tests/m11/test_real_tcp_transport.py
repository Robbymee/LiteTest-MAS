from protocol.transport.base import TransportMessage
from protocol.transport.tcp_socket import TcpSocketTransport


def test_real_tcp_transport_writes_and_reads_same_application_bytes():
    client, server = TcpSocketTransport.loopback_pair()
    try:
        receipt = client.send(TransportMessage("msg-1", "ACTION", "Planner", "Solver", b"hello"))
        received = server.receive_frame()
        assert received.message.payload == b"hello"
        assert receipt.actual_bytes_written == received.actual_bytes_read
        assert receipt.actual_bytes_written == receipt.frame_header_bytes + receipt.payload_bytes
        assert receipt.send_call_count >= 1
        assert received.recv_call_count >= 1
    finally:
        client.close()
        server.close()
