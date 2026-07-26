from llm.models import LLMResponse, LLMUsage
from protocol.transport import InMemoryTransport
from runtime.authentic_agent_runtime import AuthenticAgentRuntime


class MockBackend:
    model = "mock-m11"

    def __init__(self):
        self.calls = []

    def generate(self, request):
        role = request.metadata.get("m11_role", "unknown")
        self.calls.append((role, request.request_id))
        text = {"Planner": "plan", "Retriever": "evidence", "Solver": "def f(): pass", "Critic": "fix edge case", "Summarizer": "strategy"}[role]
        return LLMResponse(text, self.model, "mock", request.request_id, "stop", LLMUsage(3, 2, 5, True, "mock"), 0.0, False, None)


def test_authentic_runtime_has_independent_planner_solver_critic_requests_and_repair_loop():
    runtime = AuthenticAgentRuntime(InMemoryTransport())
    backend = MockBackend()
    task = {"task_id": "public:1", "function_name": "f", "signature": "def f():", "description": "return value"}
    result = runtime.run_task(backend, task, force_failure=True)
    assert result.metrics["llm_backed_agent_count"] >= 3
    assert result.metrics["planner_request_count"] >= 1
    assert result.metrics["solver_request_count"] >= 2
    assert result.metrics["critic_request_count"] >= 1
    assert result.repair_round_count >= 1
    assert result.metrics["executor_observation_count"] >= 2
    assert result.first_candidate_hash != result.final_candidate_hash
    assert any(e["event_type"] == "state_used_in_routing" for e in result.trace.state_events)
