from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def canonical_hash(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class AgentTraceEvent:
    agent_id: str
    role: str
    request_id: str
    parent_message_ids: list[str]
    input_state_hash: str
    input_message_hash: str
    provider_request_count: int
    provider_prompt_tokens: int | str
    provider_completion_tokens: int | str
    output_type: str
    output_hash: str
    state_update_hash: str
    next_action: str
    confidence: float
    abstain: bool
    timestamp: str = field(default_factory=now_iso)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class AgentTrace:
    def __init__(self) -> None:
        self.events: list[AgentTraceEvent] = []
        self.state_events: list[dict[str, Any]] = []

    def add(self, event: AgentTraceEvent) -> None:
        self.events.append(event)

    def add_state_event(self, event_type: str, **fields: Any) -> None:
        self.state_events.append({"event_type": event_type, "timestamp": now_iso(), **fields})

    def per_role_request_count(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for event in self.events:
            counts[event.role] = counts.get(event.role, 0) + event.provider_request_count
        return counts

    def summary(self) -> dict[str, Any]:
        llm_roles = {event.role for event in self.events if event.provider_request_count > 0}
        return {
            "logical_agent_count": len({event.role for event in self.events} | {"Executor"}),
            "llm_backed_agent_count": len(llm_roles),
            "provider_request_count": sum(event.provider_request_count for event in self.events),
            "per_role_request_count": self.per_role_request_count(),
            "state_update_count": len({event.state_update_hash for event in self.events}),
        }
