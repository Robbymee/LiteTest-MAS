from llm.models import LLMResponse, LLMUsage
from runtime.end_to_end_process_runtime import EndToEndTcpProcessRuntime
from runtime.tcp_agent_broker import TcpAgentBroker
import pytest


class WorkerMockBackend:
    model = "mock-worker"

    def generate(self, request):
        role = request.metadata["m11_role"]
        transport_message_id = request.metadata["transport_message_id"]
        text = f"{role} output from {transport_message_id}"
        return LLMResponse(text, self.model, "mock", request.request_id, "stop", LLMUsage(1, 1, 2, True, "mock"), 0.0, False, None)


def make_worker_mock_backend():
    return WorkerMockBackend()


def test_end_to_end_tcp_agent_chain_uses_worker_processes_and_tcp():
    runtime = EndToEndTcpProcessRuntime(make_worker_mock_backend)
    result = runtime.run_mock_repair_chain()
    assert result["unique_agent_process_count"] == 5
    assert result["broker_provider_request_count"] == 0
    assert result["per_role_request_count"]["Planner"] == 1
    assert result["per_role_request_count"]["Retriever"] == 1
    assert result["per_role_request_count"]["Solver"] == 2
    assert result["per_role_request_count"]["Critic"] == 1
    assert result["per_role_request_count"]["Summarizer"] == 1
    assert result["candidate_hash_changed"]
    assert result["state_memory_prefilter_use_count"] > 0
    assert result["state_fallback_use_count"] > 0
    assert result["memory"]["generated"] >= 1
    assert result["memory"]["accepted"] == 1
    assert result["memory"]["rejected"] == 1
    assert all(receipt["total_application_bytes_written"] == receipt["actual_bytes_written"] for receipt in result["transport_receipts"])
    broker_ack = result["production_ack"]["broker_ack_summaries"]
    assert broker_ack
    assert sum(item["ack_received_count"] for item in broker_ack.values()) >= 6
    assert sum(item["missing_ack_count"] for item in broker_ack.values()) == 0
    assert result["production_ack"]["worker_ack_summaries"]
    assert sum(item["ack_sent_count"] for item in result["production_ack"]["worker_ack_summaries"]) >= 6


def test_tcp_worker_supports_canonical_cbor_action_payloads():
    pytest.importorskip("cbor2")
    broker = TcpAgentBroker(make_worker_mock_backend, action_payload_codec="canonical_cbor")
    broker.start_worker("Planner")
    try:
        result = broker.request("Planner", "public task", parent_message_ids=[], state={"phase": "plan"}, next_action="stop")
        assert result["payload"]["role"] == "Planner"
        assert result["trace"]["role"] == "Planner"
    finally:
        broker.shutdown()

