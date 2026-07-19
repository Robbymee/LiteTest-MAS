from protocol.transport.base import TransportMessage
from protocol.transport.tcp_socket import TcpSocketTransport


def test_receipt_total_is_actual_socket_send_not_header_payload_resum():
    client, server = TcpSocketTransport.loopback_pair()
    try:
        receipt = client.send(TransportMessage("m", "HELLO", "broker", "planner", b"{}"))
        received = server.receive_frame()
        assert received.actual_bytes_read == receipt.actual_bytes_written
        assert receipt.total_application_bytes_written == receipt.actual_bytes_written
        assert receipt.actual_bytes_written == receipt.frame_header_bytes + receipt.payload_bytes
        assert receipt.hello_frame_bytes_written == receipt.actual_bytes_written
        assert receipt.data_frame_bytes_written == 0
    finally:
        client.close()
        server.close()

