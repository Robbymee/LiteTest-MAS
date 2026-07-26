from __future__ import annotations

from protocol.transport.in_memory import InMemoryTransport


class UnixSocketTransport(InMemoryTransport):
    name = "unix_socket"
