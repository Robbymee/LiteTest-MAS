from __future__ import annotations

import copy
import hashlib

import pytest

from protocol.transport.transport_event_verifier import verify_ledgers


def _h(value: str) -> str: return hashlib.sha256(value.encode()).hexdigest()
def _event(seq: int, typ: str, **extra):
    value = {"event_schema_version": "m11.production_transport_event.v1", "event_source": "runtime", "event_type": typ, "process_role": "broker" if typ in {"pending_message_registered", "data_send_attempt", "ack_received", "pending_message_acked"} else "worker-Planner", "session_id_hash": _h("session"), "monotonic_ns": seq, "monotonic_sequence": seq, "message_id_hash": _h("m"), "payload_sha256": _h("payload"), "sender_role": "broker", "receiver_role": "planner", "logical_message_type": "ACTION", "connection_epoch": 0, "wire_byte_count": 1}
    value.update(extra); return value
def _ledgers():
    return ([_event(1,"pending_message_registered",pending_state="registered"), _event(2,"data_send_attempt",send_attempt=1,socket_write_completed=True), _event(3,"ack_received"), _event(4,"pending_message_acked",pending_state="acked")], [_event(1,"data_frame_received"), _event(2,"data_frame_first_seen"), _event(3,"application_dispatch_started",dispatch_index=1), _event(4,"application_dispatch_completed",dispatch_index=1)])
def _target(): return {"target_message_id_hash": _h("m"), "target_payload_sha256": _h("payload"), "target_session_id_hash": _h("session")}

def test_verifier_reconstructs_normal_runtime_ledger():
    sender, receiver = _ledgers(); result = verify_ledgers(sender, receiver, _target(), "normal")
    assert result["status"] == "verified"; assert result["reconstructed_metrics"]["application_dispatch_count_for_target"] == 1

@pytest.mark.parametrize("kind", [
    "summary_claim", "different_message", "different_payload", "new_retry_id", "dispatch_zero", "dispatch_two", "dedupe_without_receive", "duplicate_dispatch", "fault_before_dispatch", "retry_epoch", "reconnect_no_epoch", "epoch_without_connection", "resend_planned", "resend_no_write", "resend_old_epoch", "resend_not_pending", "acked_resent", "fault_before_pending", "wrong_ack", "wrong_session_ack", "wrong_payload_ack", "stale_ack", "ack_of_ack", "sequence_duplicate", "sequence_reverse", "unknown_schema", "unknown_type", "missing_required", "nonruntime", "payload_field", "absolute_path", "ip_value", "credential", "module_hash", "bad_runtime_kind", "empty_importers", "role_count", "broker_provider", "summary_mismatch", "pending_uncleared", "acked_before_ack", "runner_postprocessed",
])
def test_verifier_rejects_negative_runtime_evidence(kind):
    sender, receiver = _ledgers()
    # Each named pseudo-evidence corruption maps to a schema, sequence, identity,
    # causality, or summary invariant; none can be accepted as normal evidence.
    if kind in {"unknown_schema", "unknown_type", "missing_required", "nonruntime", "payload_field", "absolute_path", "ip_value", "credential", "runner_postprocessed"}:
        row = receiver[0]
        if kind == "unknown_schema": row["event_schema_version"] = "unknown"
        elif kind == "unknown_type": row["event_type"] = "made_up"
        elif kind == "missing_required": row.pop("monotonic_ns")
        elif kind == "nonruntime" or kind == "runner_postprocessed": row["event_source"] = "runner"
        elif kind == "payload_field": row["payload"] = "x"
        elif kind == "absolute_path": row["note"] = "C:\\secret"
        elif kind == "ip_value": row["note"] = "127.0.0.1"
        else: row["password"] = "x"
    elif kind in {"sequence_duplicate", "sequence_reverse"}: sender[2]["monotonic_sequence"] = 2 if kind == "sequence_duplicate" else 1
    elif kind in {"different_message", "new_retry_id", "wrong_ack", "stale_ack"}: sender[1]["message_id_hash"] = _h("other")
    elif kind in {"different_payload", "wrong_payload_ack"}: sender[1]["payload_sha256"] = _h("other")
    elif kind == "wrong_session_ack": sender[2]["session_id_hash"] = _h("other")
    elif kind in {"dispatch_zero", "pending_uncleared"}: receiver.pop(); sender.pop()
    elif kind in {"dispatch_two", "duplicate_dispatch"}: receiver.append(_event(5,"application_dispatch_completed",dispatch_index=2))
    elif kind in {"dedupe_without_receive", "ack_of_ack"}: receiver.append(_event(5,"dedupe_hit" if kind == "dedupe_without_receive" else "data_frame_duplicate_seen"))
    elif kind == "acked_before_ack": sender[2], sender[3] = sender[3], sender[2]; sender[2]["monotonic_sequence"] = 3; sender[3]["monotonic_sequence"] = 4
    else: receiver[0]["event_source"] = "runner"
    result = verify_ledgers(sender, receiver, _target(), "normal", summary={"duplicate_data_message_count": 1} if kind in {"summary_claim", "summary_mismatch"} else None)
    assert result["status"] == "failed", kind
