from __future__ import annotations

from typing import Any


def compute_authenticity_metrics(trace_summary: dict[str, Any], extra: dict[str, Any] | None = None) -> dict[str, Any]:
    extra = extra or {}
    per_role = trace_summary.get("per_role_request_count", {})
    return {
        "logical_agent_count": trace_summary.get("logical_agent_count", 0),
        "llm_backed_agent_count": trace_summary.get("llm_backed_agent_count", 0),
        "provider_request_count": trace_summary.get("provider_request_count", 0),
        "per_role_request_count": per_role,
        "planner_request_count": per_role.get("Planner", 0),
        "solver_request_count": per_role.get("Solver", 0),
        "critic_request_count": per_role.get("Critic", 0),
        "inter_agent_message_count": extra.get("inter_agent_message_count", 0),
        "state_update_count": trace_summary.get("state_update_count", 0),
        "executor_observation_count": extra.get("executor_observation_count", 0),
        "repair_round_count": extra.get("repair_round_count", 0),
        "critic_feedback_applied_count": extra.get("critic_feedback_applied_count", 0),
        "retriever_evidence_used_count": extra.get("retriever_evidence_used_count", 0),
        "memory_applied_count": extra.get("memory_applied_count", 0),
    }
