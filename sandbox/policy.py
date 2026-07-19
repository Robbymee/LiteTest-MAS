from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SandboxPolicy:
    cpu_time_seconds: int = 2
    wall_time_seconds: int = 5
    memory_mb: int = 256
    output_bytes: int = 8192
    allow_network: bool = False
    allow_subprocess: bool = False
    capability_level: str = "process_timeout_only"
