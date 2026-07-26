from __future__ import annotations

from dataclasses import dataclass


@dataclass
class WorkerLifecycle:
    worker_id: str
    agent_id: str
    role: str
    pid: int
    status: str
    started_at: str
    stopped_at: str | None = None
