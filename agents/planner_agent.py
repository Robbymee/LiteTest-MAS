from __future__ import annotations

from agents.base_authentic import AuthenticLLMAgent, safe_json_payload
from runtime.agent_context import AgentContext


class PlannerAgent(AuthenticLLMAgent):
    role = "Planner"
    output_type = "implementation_plan"

    def build_prompt(self, context: AgentContext) -> str:
        return safe_json_payload(self.role, context) + "\nReturn plan, risks, edge_cases, next_action."

    def parse_output(self, text: str, context: AgentContext) -> dict[str, object]:
        return {"plan_text": text.strip(), "risks": ["boundary"], "edge_cases": [], "next_action": "retrieve", "confidence": 0.6}
