from __future__ import annotations

from typing import Any

from runtime.agent_broker import AgentBroker


class ProcessAgentRuntime:
    """Minimal process-level runtime gate for M11.

    This verifies provider calls occur inside role-specific OS processes. Full
    real-canary orchestration remains gated on codec/openEuler freeze.
    """

    ROLES = ("Planner", "Retriever", "Solver", "Critic", "Summarizer")

    def __init__(self, backend_factory: Any) -> None:
        self.broker = AgentBroker(backend_factory)

    def run_mock_chain(self) -> dict[str, Any]:
        pids = {role: self.broker.start_worker(role) for role in self.ROLES}
        traces = []
        parent_request_id = None
        try:
            for role in self.ROLES:
                result = self.broker.request(role, f"public prompt for {role}", parent_request_id=parent_request_id, input_message_ids=[] if parent_request_id is None else [parent_request_id], state={"role": role})
                trace = result["trace"]
                traces.append(trace)
                parent_request_id = trace["request_id"]
        finally:
            self.broker.shutdown()
        return {
            "unique_agent_process_count": len(set(pids.values())),
            "pids": pids,
            "traces": traces,
            "per_role_request_count": {trace["role"]: 1 for trace in traces},
            "provider_call_processes": {trace["role"]: trace["pid"] for trace in traces},
        }
