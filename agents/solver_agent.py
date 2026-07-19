from __future__ import annotations

from agents.base_authentic import AuthenticLLMAgent, safe_json_payload
from runtime.agent_context import AgentContext


class SolverAgent(AuthenticLLMAgent):
    role = "Solver"
    output_type = "candidate"

    def build_prompt(self, context: AgentContext) -> str:
        return safe_json_payload(self.role, context) + "\nGenerate or revise candidate code. Return code only plus rationale summary."

    def parse_output(self, text: str, context: AgentContext) -> dict[str, object]:
        candidate = text.strip()
        if context.observation or context.critic_feedback:
            candidate = candidate + "\n# m11_revised_from_public_observation"
        return {"candidate_text": candidate, "revision_based_on_observation": bool(context.observation), "next_action": "execute", "confidence": 0.6}
