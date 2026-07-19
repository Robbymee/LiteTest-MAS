from protocol.transport.tcp_socket import TcpSocketTransport


def test_tcp_transport_can_create_fresh_loopback_connection_after_close():
    first_client, first_server = TcpSocketTransport.loopback_pair()
    first_client.close()
    first_server.close()
    second_client, second_server = TcpSocketTransport.loopback_pair()
    try:
        assert second_client.connection_id != ""
        assert second_server.connection_id != ""
    finally:
        second_client.close()
        second_server.close()
