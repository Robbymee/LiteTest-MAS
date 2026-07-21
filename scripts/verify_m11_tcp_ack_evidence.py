from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


REQUIRED_FIELDS = {
    "status",
    "socket_family",
    "transport_protocol_version",
    "ack_protocol_version",
    "message_count",
    "data_message_count",
    "ack_required_message_count",
    "ack_sent_count",
    "ack_received_count",
    "ack_count",
    "missing_ack_count",
    "duplicate_ack_count",
    "unexpected_ack_count",
    "ack_timeout_count",
    "retry_trigger_count",
    "retry_success_count",
    "reconnect_trigger_count",
    "reconnect_success_count",
    "acked_message_ids_sha256",
    "sent_message_ids_sha256",
    "received_message_ids_sha256",
    "client_data_send_bytes",
    "server_data_receive_bytes",
    "server_ack_send_bytes",
    "client_ack_receive_bytes",
    "total_actual_send_bytes",
    "total_actual_receive_bytes",
    "data_byte_match_ratio",
    "ack_byte_match_ratio",
    "all_required_messages_acked",
    "sender_pid",
    "receiver_pid",
    "start_time",
    "end_time",
    "exit_code",
}


def validate_tcp_ack_evidence(evidence: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    missing = sorted(REQUIRED_FIELDS - set(evidence))
    errors.extend(f"missing_field:{field}" for field in missing)
    if evidence.get("status") != "verified_gate_evidence":
        errors.append("status_not_verified_gate_evidence")
    if evidence.get("socket_family") != "AF_INET":
        errors.append("socket_family_not_af_inet")
    if evidence.get("ack_count") != evidence.get("ack_received_count"):
        errors.append("ack_count_not_equal_ack_received_count")
    required = int(evidence.get("ack_required_message_count", -1) or -1)
    sent = int(evidence.get("ack_sent_count", -1) or -1)
    received = int(evidence.get("ack_received_count", -1) or -1)
    if int(evidence.get("data_message_count", 0) or 0) <= 0:
        errors.append("data_message_count_not_positive")
    if required <= 0:
        errors.append("ack_required_message_count_not_positive")
    if sent <= 0:
        errors.append("ack_sent_count_not_positive")
    if received <= 0:
        errors.append("ack_received_count_not_positive")
    if int(evidence.get("ack_count", 0) or 0) <= 0:
        errors.append("ack_count_not_positive")
    if sent != required:
        errors.append("ack_sent_count_mismatch")
    if received != required:
        errors.append("ack_received_count_mismatch")
    if int(evidence.get("missing_ack_count", 0) or 0) != 0:
        errors.append("missing_ack_count_nonzero")
    if int(evidence.get("unexpected_ack_count", 0) or 0) != 0:
        errors.append("unexpected_ack_count_nonzero")
    if evidence.get("all_required_messages_acked") is not True:
        errors.append("all_required_messages_acked_not_true")
    if evidence.get("client_data_send_bytes") != evidence.get("server_data_receive_bytes"):
        errors.append("data_bytes_mismatch")
    if evidence.get("server_ack_send_bytes") != evidence.get("client_ack_receive_bytes"):
        errors.append("ack_bytes_mismatch")
    if evidence.get("data_byte_match_ratio") != 1.0:
        errors.append("data_byte_match_ratio_not_one")
    if evidence.get("ack_byte_match_ratio") != 1.0:
        errors.append("ack_byte_match_ratio_not_one")
    if int(evidence.get("retry_trigger_count", 0) or 0) < 1:
        errors.append("retry_trigger_count_missing")
    if int(evidence.get("retry_success_count", 0) or 0) < 1:
        errors.append("retry_success_count_missing")
    if int(evidence.get("reconnect_trigger_count", 0) or 0) < 1:
        errors.append("reconnect_trigger_count_missing")
    if int(evidence.get("reconnect_success_count", 0) or 0) < 1:
        errors.append("reconnect_success_count_missing")
    if evidence.get("acked_message_ids_sha256") != evidence.get("sent_message_ids_sha256"):
        errors.append("acked_message_ids_hash_mismatch")
    if evidence.get("exit_code") != 0:
        errors.append("exit_code_nonzero")
    return {"valid": not errors, "errors": errors}


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) != 1:
        print("usage: verify_m11_tcp_ack_evidence.py <tcp-evidence.json>", file=sys.stderr)
        return 2
    evidence = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    result = validate_tcp_ack_evidence(evidence)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
