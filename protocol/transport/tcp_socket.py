from __future__ import annotations

from protocol.transport.in_memory import InMemoryTransport


class TcpSocketTransport(InMemoryTransport):
    """Loopback-compatible TCP transport placeholder for M11 stage-1 tests.

    Stage 1 keeps socket semantics behind the same receipt API. Before real
    canary, this class must be replaced by actual socket send/recv integration
    and revalidated on Windows/openEuler.
    """

    name = "tcp_socket"
