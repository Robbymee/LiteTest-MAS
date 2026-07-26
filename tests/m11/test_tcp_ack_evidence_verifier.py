from __future__ import annotations

from copy import deepcopy

from protocol.transport.application_ack import run_application_ack_gate
from scripts.verify_m11_tcp_ack_evidence import validate_tcp_ack_evidence


def valid_evidence() -> dict:
    evidence = run_application_ack_gate()
    assert evidence["status"] == "verified_gate_evidence"
    return evidence


def assert_invalid_with(evidence: dict, error: str) -> None:
    result = validate_tcp_ack_evidence(evidence)
    assert not result["valid"]
    assert error in result["errors"]


def test_real_normal_retry_reconnect_ack_gate_passes_verifier():
    result = validate_tcp_ack_evidence(valid_evidence())
    assert result == {"valid": True, "errors": []}


def test_ack_count_zero_fails_verifier():
    evidence = valid_evidence()
    evidence["ack_count"] = 0
    evidence["ack_received_count"] = 0
    assert_invalid_with(evidence, "ack_received_count_not_positive")


def test_ack_sent_positive_but_ack_received_zero_fails_verifier():
    evidence = valid_evidence()
    evidence["ack_received_count"] = 0
    evidence["ack_count"] = 0
    assert_invalid_with(evidence, "ack_received_count_not_positive")


def test_missing_ack_fails_verifier():
    evidence = valid_evidence()
    evidence["missing_ack_count"] = 1
    evidence["all_required_messages_acked"] = False
    assert_invalid_with(evidence, "missing_ack_count_nonzero")


def test_forged_verified_status_with_inconsistent_counts_fails():
    evidence = valid_evidence()
    evidence["status"] = "verified_gate_evidence"
    evidence["ack_required_message_count"] += 1
    assert_invalid_with(evidence, "ack_sent_count_mismatch")


def test_ack_bytes_mismatch_fails_verifier():
    evidence = valid_evidence()
    evidence["client_ack_receive_bytes"] += 1
    evidence["ack_byte_match_ratio"] = 0.99
    assert_invalid_with(evidence, "ack_bytes_mismatch")


def test_data_bytes_mismatch_fails_verifier():
    evidence = valid_evidence()
    evidence["server_data_receive_bytes"] += 1
    evidence["data_byte_match_ratio"] = 0.99
    assert_invalid_with(evidence, "data_bytes_mismatch")


def test_v5_tcp_evidence_shape_is_rejected():
    v5 = {
        "status": "verified_gate_evidence",
        "socket_family": "AF_INET",
        "message_count": 42,
        "ack_count": 0,
        "actual_send_bytes": 12133,
        "actual_receive_bytes": 12133,
        "byte_match_ratio": 1.0,
        "exit_code": 0,
    }
    result = validate_tcp_ack_evidence(deepcopy(v5))
    assert not result["valid"]
    assert "ack_required_message_count_not_positive" in result["errors"]
    assert "missing_field:ack_received_count" in result["errors"]
