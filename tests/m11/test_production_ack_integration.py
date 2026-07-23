from runtime.end_to_end_process_runtime import EndToEndTcpProcessRuntime
from runtime.tcp_agent_broker import TcpAgentBroker
from tests.m11.test_end_to_end_tcp_agent_chain import make_worker_mock_backend


def test_production_role_chain_retries_unacked_action_once_without_duplicate_dispatch():
    runtime = EndToEndTcpProcessRuntime(make_worker_mock_backend)
    runtime.broker = TcpAgentBroker(
        make_worker_mock_backend,
        fault_injection={"workers": {"Planner": {"suppress_first_ack_for": "broker-Planner-11"}}},
    )
    result = runtime.run_mock_repair_chain()
    planner_ack = next(item for item in result["production_ack"]["worker_ack_summaries"] if item["process_role"] == "worker-Planner")
    broker_planner = result["production_ack"]["broker_ack_summaries"]["Planner"]
    assert broker_planner["retry_trigger_count"] >= 1
    assert broker_planner["retry_success_count"] >= 1
    assert planner_ack["duplicate_data_message_count"] >= 1
    assert planner_ack["duplicate_application_dispatch_count"] == 0
    assert planner_ack["application_dispatch_by_message"]["broker-Planner-11"] == 1
    assert result["per_role_request_count"]["Planner"] == 1


def test_production_role_chain_reconnects_unacked_action_without_duplicate_dispatch():
    runtime = EndToEndTcpProcessRuntime(make_worker_mock_backend)
    runtime.broker = TcpAgentBroker(
        make_worker_mock_backend,
        fault_injection={"workers": {"Planner": {"close_before_ack_for": "broker-Planner-11"}}},
    )
    result = runtime.run_mock_repair_chain()
    planner_ack = next(item for item in result["production_ack"]["worker_ack_summaries"] if item["process_role"] == "worker-Planner")
    broker_planner = result["production_ack"]["broker_ack_summaries"]["Planner"]
    assert broker_planner["reconnect_trigger_count"] >= 1
    assert broker_planner["reconnect_success_count"] >= 1
    assert broker_planner["missing_ack_count"] == 0
    assert planner_ack["duplicate_application_dispatch_count"] == 0
    assert planner_ack["duplicate_data_message_count"] >= 1
    assert planner_ack["application_dispatch_by_message"]["broker-Planner-11"] == 1
    assert result["per_role_request_count"]["Planner"] == 1
