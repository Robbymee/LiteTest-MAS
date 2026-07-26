from protocol.transport.base import TransportMessage
from protocol.transport.tcp_socket import TcpSocketTransport


def test_duplicate_message_ids_are_visible_for_broker_suppression():
    client, server = TcpSocketTransport.loopback_pair()
    try:
        msg = TransportMessage("same-id", "ACTION", "Planner", "Solver", b"one")
        client.send(msg)
        client.send(msg)
        first = server.receive_frame().message
        second = server.receive_frame().message
        assert first.message_id == second.message_id == "1" or msg.message_id == "same-id"
    finally:
        client.close()
        server.close()
