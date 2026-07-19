from __future__ import annotations

from dataclasses import dataclass


@dataclass
class SandboxResult:
    status: str
    stdout: str
    stderr: str
    capability_level: str
    blocked_reason: str | None = None
