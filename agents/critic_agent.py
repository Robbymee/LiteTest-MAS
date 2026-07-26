from __future__ import annotations

from agents.base_authentic import AuthenticLLMAgent, safe_json_payload
from runtime.agent_context import AgentContext


class CriticAgent(AuthenticLLMAgent):
    role = "Critic"
    output_type = "repair_advice"

    def build_prompt(self, context: AgentContext) -> str:
        return safe_json_payload(self.role, context) + "\nUse only sanitized public execution feedback. Suggest repair."

    def parse_output(self, text: str, context: AgentContext) -> dict[str, object]:
        return {"diagnosis": text.strip(), "repair_steps": ["revise candidate"], "next_action": "repair", "confidence": 0.6}
