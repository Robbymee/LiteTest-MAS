from __future__ import annotations

from agents.base_authentic import AuthenticLLMAgent, safe_json_payload
from runtime.agent_context import AgentContext


class RetrieverAgent(AuthenticLLMAgent):
    role = "Retriever"
    output_type = "evidence"

    def build_prompt(self, context: AgentContext) -> str:
        return safe_json_payload(self.role, context) + "\nExplain which public memories apply or conflict."

    def parse_output(self, text: str, context: AgentContext) -> dict[str, object]:
        return {"evidence_text": text.strip(), "accepted_memory_ids": [m.get("memory_id") for m in context.memory], "next_action": "solve", "confidence": 0.6}
