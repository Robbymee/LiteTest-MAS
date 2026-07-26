from llm.models import LLMResponse, LLMUsage
from runtime.process_agent_runtime import ProcessAgentRuntime


class WorkerMockBackend:
    model = "mock-worker"

    def generate(self, request):
        role = request.metadata["m11_role"]
        return LLMResponse(role, self.model, "mock", request.request_id, "stop", LLMUsage(1, 1, 2, True, "mock"), 0.0, False, None)


def make_worker_mock_backend():
    return WorkerMockBackend()


def test_provider_calls_happen_in_role_specific_processes():
    runtime = ProcessAgentRuntime(make_worker_mock_backend)
    result = runtime.run_mock_chain()
    assert result["unique_agent_process_count"] == 5
    assert set(result["per_role_request_count"]) == {"Planner", "Retriever", "Solver", "Critic", "Summarizer"}
    assert len({trace["request_id"] for trace in result["traces"]}) == 5
