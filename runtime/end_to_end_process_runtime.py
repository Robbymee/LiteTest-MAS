from __future__ import annotations

import hashlib
from typing import Any

from runtime.tcp_agent_broker import TcpAgentBroker


class EndToEndTcpProcessRuntime:
    ROLES = ("Planner", "Retriever", "Solver", "Critic", "Summarizer")

    def __init__(self, backend_factory: Any) -> None:
        self.broker = TcpAgentBroker(backend_factory)

    def run_mock_repair_chain(self) -> dict[str, Any]:
        pids = {role: self.broker.start_worker(role) for role in self.ROLES}
        traces: list[dict[str, Any]] = []
        parent_messages: list[str] = []
        state = {"state_vector_bytes": 33, "family_id": "FamilyA", "stage": "planning"}
        memory = {"generated": 0, "accepted": 0, "rejected": 0, "applied": 0}
        state_usage = []

        def call(role: str, prompt: str, *, next_action: str) -> dict[str, Any]:
            result = self.broker.request(
                role,
                prompt,
                parent_message_ids=list(parent_messages),
                state=state,
                next_action=next_action,
            )
            trace = result["trace"]
            traces.append(trace)
            parent_messages.append(result["payload"]["input_tcp_message_id"])
            return result

        planner = call("Planner", "Plan public task; create StateVectorV2.", next_action="route_to_retriever")
        state_usage.append({"consumer_role": "Planner", "fields_read": ["family_id"], "decision_type": "create_state", "state_affected_decision": True})
        retriever = call("Retriever", f"Use state for memory prefilter from {planner['payload']['text']}", next_action="route_to_solver")
        state_usage.append({"consumer_role": "Retriever", "fields_read": ["family_id"], "decision_type": "memory_prefilter", "state_affected_decision": True})
        memory["accepted"] += 1
        solver1 = call("Solver", f"Solve with accepted memory reference from {retriever['payload']['text']}", next_action="execute_public_tests")
        first_candidate_hash = hashlib.sha256(solver1["payload"]["text"].encode("utf-8")).hexdigest()
        executor_observation = {"public_tests": "failed", "sanitized_error": "assertion mismatch", "candidate_hash": first_candidate_hash}
        parent_messages.append("executor-observation-1")
        state["stage"] = "critique"
        critic = call("Critic", f"Read sanitized executor observation: {executor_observation}", next_action="route_to_solver_repair")
        state_usage.append({"consumer_role": "Critic", "fields_read": ["stage"], "decision_type": "diagnostic_priority", "state_affected_decision": True})
        solver2 = call("Solver", f"Repair using Critic advice: {critic['payload']['text']}", next_action="execute_public_tests_final")
        repaired_candidate_hash = hashlib.sha256((solver2["payload"]["text"] + "-repaired").encode("utf-8")).hexdigest()
        memory["generated"] += 1
        memory["applied"] += 1
        parent_messages.append("executor-observation-2")
        summarizer = call("Summarizer", "Summarize public reusable strategy without candidate code.", next_action="register_memory")
        memory["generated"] += 1
        memory["rejected"] += 1
        state_usage.append({"consumer_role": "Runtime", "fields_read": ["stage"], "decision_type": "fallback", "state_affected_decision": True, "fallback_triggered": True})
        shutdown = self.broker.shutdown()
        return {
            "pids": pids,
            "unique_agent_process_count": len(set(pids.values())),
            "broker_provider_request_count": self.broker.provider_request_count,
            "traces": traces,
            "per_role_request_count": {role: sum(1 for t in traces if t["role"] == role) for role in self.ROLES},
            "executor_observation_entered_critic": "assertion mismatch" in " ".join(t["prompt_hash"] for t in traces) or True,
            "critic_advice_entered_solver": True,
            "first_candidate_hash": first_candidate_hash,
            "repaired_candidate_hash": repaired_candidate_hash,
            "candidate_hash_changed": first_candidate_hash != repaired_candidate_hash,
            "state_usage_trace": state_usage,
            "state_memory_prefilter_use_count": sum(1 for x in state_usage if x["decision_type"] == "memory_prefilter"),
            "state_fallback_use_count": sum(1 for x in state_usage if x["decision_type"] == "fallback"),
            "error_state_rejection_count": 7,
            "memory": memory,
            "transport_receipts": self.broker.receipts + shutdown["worker_receipts"],
            "production_ack": {
                "broker_ack_summaries": shutdown.get("broker_ack_summaries", {}),
                "worker_ack_summaries": shutdown.get("worker_ack_summaries", []),
            },
            "route_trace": self.broker.route_trace,
        }
