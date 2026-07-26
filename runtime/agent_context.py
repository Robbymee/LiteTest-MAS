from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentContext:
    task: dict[str, Any]
    state: dict[str, Any] = field(default_factory=dict)
    plan: dict[str, Any] | None = None
    evidence: list[dict[str, Any]] = field(default_factory=list)
    candidate: str = ""
    observation: dict[str, Any] | None = None
    critic_feedback: dict[str, Any] | None = None
    memory: list[dict[str, Any]] = field(default_factory=list)
    public_tests: list[str] = field(default_factory=list)
