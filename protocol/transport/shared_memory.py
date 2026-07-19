from __future__ import annotations

from protocol.transport.in_memory import InMemoryTransport


class SharedMemoryTransport(InMemoryTransport):
    name = "shared_memory_optional"
