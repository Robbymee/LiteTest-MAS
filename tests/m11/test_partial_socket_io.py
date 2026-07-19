from protocol.transport.tcp_socket import TcpSocketTransport
from protocol.transport.base import TransportMessage


def test_tcp_transport_handles_large_payload_with_read_exact():
    client, server = TcpSocketTransport.loopback_pair()
    payload = b"x" * 10000
    try:
        receipt = client.send(TransportMessage("msg-large", "MEMORY", "Retriever", "Solver", payload))
        received = server.receive_frame()
        assert received.message.payload == payload
        assert receipt.actual_bytes_written == received.actual_bytes_read
    finally:
        client.close()
        server.close()
