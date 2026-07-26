from __future__ import annotations

from multiprocessing import Pipe, Process
from typing import Any

from runtime.agent_worker import agent_worker_main


class AgentBroker:
    def __init__(self, backend_factory: Any) -> None:
        self.backend_factory = backend_factory
        self.workers: dict[str, tuple[Process, Any]] = {}

    def start_worker(self, role: str) -> int:
        parent, child = Pipe()
        proc = Process(target=agent_worker_main, args=(role, role.lower(), child, self.backend_factory), daemon=True)
        proc.start()
        self.workers[role] = (proc, parent)
        return proc.pid or -1

    def request(self, role: str, prompt: str, **fields: Any) -> dict[str, Any]:
        proc, conn = self.workers[role]
        conn.send({"prompt": prompt, **fields})
        result = conn.recv()
        result["pid"] = proc.pid
        return result

    def shutdown(self) -> None:
        for proc, conn in self.workers.values():
            if proc.is_alive():
                conn.send({"type": "shutdown"})
                proc.join(timeout=3)
            conn.close()
