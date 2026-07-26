from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone


@dataclass
class ProviderRequestTrace:
    worker_id: str
    agent_id: str
    role: str
    pid: int
    process_start_time: str
    provider_endpoint_logical_name: str
    request_id: str
    parent_request_id: str | None
    input_message_ids: list[str]
    input_state_hash: str
    prompt_hash: str
    provider_prompt_tokens: int | str
    provider_completion_tokens: int | str
    output_hash: str
    state_update_hash: str
    next_action: str
    process_exit_status: str = "running"

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()
