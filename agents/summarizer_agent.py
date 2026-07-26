from __future__ import annotations

from agents.base_authentic import AuthenticLLMAgent, safe_json_payload
from runtime.agent_context import AgentContext


class SummarizerAgent(AuthenticLLMAgent):
    role = "Summarizer"
    output_type = "memory_candidate"

    def build_prompt(self, context: AgentContext) -> str:
        return safe_json_payload(self.role, context) + "\nSummarize reusable public strategy. Do not include candidate code."

    def parse_output(self, text: str, context: AgentContext) -> dict[str, object]:
        return {"reusable_strategy": text.strip()[:400], "validation_status": "public_only", "next_action": "write_memory", "confidence": 0.6}
