from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from llm.models import LLMMessage, LLMRequest
from runtime.agent_context import AgentContext
from runtime.agent_trace import AgentTrace, AgentTraceEvent, canonical_hash


@dataclass
class AgentOutput:
    role: str
    output_type: str
    payload: dict[str, Any]
    request_id: str
    prompt_tokens: int | str
    completion_tokens: int | str


class AuthenticLLMAgent:
    role = "Agent"
    output_type = "structured"

    def __init__(self, agent_id: str | None = None) -> None:
        self.agent_id = agent_id or self.role.lower()
        self.local_state: dict[str, Any] = {}

    def build_prompt(self, context: AgentContext) -> str:
        raise NotImplementedError

    def parse_output(self, text: str, context: AgentContext) -> dict[str, Any]:
        return {"text": text.strip()}

    def run(self, backend: Any, context: AgentContext, trace: AgentTrace, parent_message_ids: list[str] | None = None) -> AgentOutput:
        prompt = self.build_prompt(context)
        response = backend.generate(
            LLMRequest(
                (LLMMessage("system", f"You are the {self.role}. Return concise JSON-like structured output."), LLMMessage("user", prompt)),
                backend.model,
                temperature=0,
                max_tokens=256,
                seed=42,
                metadata={"m11_role": self.role, "agent_id": self.agent_id},
            )
        )
        payload = self.parse_output(response.text, context)
        self.local_state["last_output_hash"] = canonical_hash(payload)
        usage = response.usage
        event = AgentTraceEvent(
            agent_id=self.agent_id,
            role=self.role,
            request_id=response.request_id,
            parent_message_ids=parent_message_ids or [],
            input_state_hash=canonical_hash(context.state),
            input_message_hash=canonical_hash({"prompt": prompt}),
            provider_request_count=1,
            provider_prompt_tokens=usage.prompt_tokens if usage.usage_available else "unavailable",
            provider_completion_tokens=usage.completion_tokens if usage.usage_available else "unavailable",
            output_type=self.output_type,
            output_hash=canonical_hash(payload),
            state_update_hash=canonical_hash(self.local_state),
            next_action=str(payload.get("next_action", "")),
            confidence=float(payload.get("confidence", 0.5)),
            abstain=bool(payload.get("abstain", False)),
        )
        trace.add(event)
        return AgentOutput(self.role, self.output_type, payload, response.request_id, event.provider_prompt_tokens, event.provider_completion_tokens)


def safe_json_payload(role: str, context: AgentContext) -> str:
    data = {
        "task_id": context.task.get("task_id"),
        "function_name": context.task.get("function_name"),
        "signature": context.task.get("signature"),
        "description": context.task.get("description"),
        "plan": context.plan,
        "evidence": context.evidence,
        "observation": context.observation,
        "critic_feedback": context.critic_feedback,
        "memory": context.memory,
    }
    return f"Role={role}\nPublic task and public state only:\n{json.dumps(data, ensure_ascii=False, sort_keys=True)}"
