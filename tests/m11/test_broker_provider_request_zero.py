from tests.m11.test_end_to_end_tcp_agent_chain import make_worker_mock_backend
from runtime.end_to_end_process_runtime import EndToEndTcpProcessRuntime


def test_broker_never_calls_provider_in_tcp_runtime():
    runtime = EndToEndTcpProcessRuntime(make_worker_mock_backend)
    result = runtime.run_mock_repair_chain()
    assert result["broker_provider_request_count"] == 0

