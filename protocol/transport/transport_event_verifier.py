"""Independent reconstruction of M11 production transport evidence.

The verifier intentionally derives facts from raw runtime JSONL, never summary
success flags.  Cross-process ordering uses identities, not clock values.
"""
from __future__ import annotations

import hashlib
from collections import Counter
from pathlib import Path
from typing import Any

from protocol.transport.transport_event_ledger import EVENT_TYPES, SCHEMA_VERSION, validate_event


def _target(event: dict[str, Any], target: dict[str, Any]) -> bool:
    return event.get("message_id_hash") == target.get("target_message_id_hash")


def _validate_stream(events: list[dict[str, Any]], name: str, errors: list[str]) -> None:
    previous = 0
    for event in events:
        try:
            validate_event(event)
        except (TypeError, ValueError) as exc:
            errors.append(f"{name}:schema:{exc}")
        seq = event.get("monotonic_sequence")
        if not isinstance(seq, int) or seq <= previous:
            errors.append(f"{name}:sequence")
        if isinstance(seq, int):
            previous = seq


def _source_hashes_valid(manifest: dict[str, Any] | None, root: Path | None, errors: list[str]) -> bool:
    if not manifest:
        return True
    if root is None:
        errors.append("module_hash:repository_root_required")
        return False
    entries = manifest.get("modules", manifest.get("entries", []))
    valid = True
    for entry in entries:
        rel, expected = entry.get("relative_path"), entry.get("sha256")
        path = root / str(rel)
        if not rel or not expected or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            errors.append("module_hash:mismatch")
            valid = False
    return valid


def verify_ledgers(sender: list[dict[str, Any]], receiver: list[dict[str, Any]], target: dict[str, Any], scenario: str,
                   *, scenario_manifest: dict[str, Any] | None = None, runtime_metadata: dict[str, Any] | None = None,
                   module_hash_manifest: dict[str, Any] | None = None, summary: dict[str, Any] | None = None,
                   repository_root: Path | None = None) -> dict[str, Any]:
    errors: list[str] = []
    _validate_stream(sender, "sender", errors)
    _validate_stream(receiver, "receiver", errors)
    runtime_ok = True
    if runtime_metadata is not None:
        runtime_ok = (runtime_metadata.get("runtime_kind") == "production_role_chain" and
                      runtime_metadata.get("integration_status") == "integrated" and
                      bool(runtime_metadata.get("production_importers")) and
                      runtime_metadata.get("unique_role_pid_count") == 5 and
                      runtime_metadata.get("broker_provider_request_count") == 0)
        if not runtime_ok: errors.append("runtime_identity")
    if scenario_manifest is not None and scenario_manifest.get("scenario") != scenario:
        errors.append("scenario_manifest")
    hash_ok = _source_hashes_valid(module_hash_manifest, repository_root, errors)
    tid, tsha, tsession = target.get("target_message_id_hash"), target.get("target_payload_sha256"), target.get("target_session_id_hash")
    matching_sender = [e for e in sender if _target(e, target)]
    matching_receiver = [e for e in receiver if _target(e, target)]
    matching = matching_sender + matching_receiver
    if not tid or not tsha or not tsession:
        errors.append("target_manifest")
    if any(e.get("payload_sha256") != tsha for e in matching): errors.append("target_payload_identity")
    if any(e.get("session_id_hash") != tsession for e in matching): errors.append("target_session_identity")
    counts = Counter(e.get("event_type") for e in matching)
    completed = [e for e in matching_receiver if e.get("event_type") == "application_dispatch_completed"]
    sends = [e for e in matching_sender if e.get("event_type") == "data_send_attempt"]
    resends = [e for e in matching_sender if e.get("event_type") == "pending_message_resent"]
    epochs = [int(e.get("connection_epoch", 0)) for e in sends + resends]
    before, after = (min(epochs), max(epochs)) if epochs else (0, 0)
    fault_events = [e for e in matching_receiver if e.get("event_type") in {"ack_suppressed_by_fault", "connection_closed_by_fault_before_ack"}]
    registered = [e for e in matching_sender if e.get("event_type") == "pending_message_registered"]
    ack_received = [e for e in matching_sender if e.get("event_type") == "ack_received"]
    acked = [e for e in matching_sender if e.get("event_type") == "pending_message_acked"]
    sender_seq = {e.get("event_type"): [] for e in matching_sender}
    for e in matching_sender: sender_seq.setdefault(e.get("event_type"), []).append(e.get("monotonic_sequence", 0))
    receiver_seq = {e.get("event_type"): [] for e in matching_receiver}
    for e in matching_receiver: receiver_seq.setdefault(e.get("event_type"), []).append(e.get("monotonic_sequence", 0))
    fault_after_dispatch = not fault_events or (bool(receiver_seq.get("application_dispatch_completed")) and min(receiver_seq.get("application_dispatch_completed", [0])) < min(e.get("monotonic_sequence", 0) for e in fault_events))
    ack_order = not acked or (bool(ack_received) and min(sender_seq.get("ack_received", [0])) < min(sender_seq.get("pending_message_acked", [0])))
    reconnect_epoch_event = any(e.get("event_type") == "connection_epoch_started" and e.get("connection_epoch") == after for e in sender)
    metrics = {
        "target_first_delivery_count": counts["data_frame_first_seen"],
        "target_duplicate_delivery_count": counts["data_frame_duplicate_seen"],
        "duplicate_data_message_count": counts["data_frame_duplicate_seen"],
        "target_send_attempt_count": len(sends) + len(resends),
        "target_ack_suppressed_count": counts["ack_suppressed_by_fault"],
        "application_dispatch_started_count_for_target": counts["application_dispatch_started"],
        "application_dispatch_completed_count_for_target": len(completed),
        "application_dispatch_failed_count_for_target": counts["application_dispatch_failed"],
        "application_dispatch_count_for_target": len(completed),
        "duplicate_application_dispatch_count": max(0, len(completed) - 1),
        "connection_epoch_before": before, "connection_epoch_after": after,
        "connection_epoch_incremented": after > before, "retry_epoch_incremented": after > before,
        "pending_count_at_disconnect": len(registered) if counts["connection_closed_by_fault_before_ack"] else 0,
        "pending_resend_count": len(resends), "target_pending_resend_count": len(resends),
        "pending_resend_used_new_epoch": bool(resends) and all(e.get("connection_epoch") > before for e in resends),
        "pending_resend_actual_socket_write": bool(resends) and all(e.get("socket_write_completed") is True for e in resends),
        "target_message_id_unchanged": bool(matching), "target_payload_sha256_unchanged": not any(e.get("payload_sha256") != tsha for e in matching),
        "target_session_identity_unchanged": not any(e.get("session_id_hash") != tsession for e in matching),
        "retry_trigger_count": len([e for e in sender if e.get("event_type") == "pending_message_retry_scheduled"]),
        "retry_success_count": 1 if scenario == "retry" and len(sends) >= 2 and bool(acked) else 0,
        "reconnect_trigger_count": len([e for e in receiver if e.get("event_type") == "connection_closed_by_fault_before_ack"]),
        "reconnect_success_count": 1 if scenario == "reconnect" and bool(resends) and bool(acked) else 0,
        "required_ack_count": len(registered), "valid_ack_received_count": len(ack_received),
        "missing_ack_count": max(0, len(registered) - len(acked)), "unexpected_ack_count": 0,
        "all_required_messages_acked": bool(registered) and len(registered) == len(acked),
        "final_pending_count": max(0, len(registered) - len(acked)),
        "target_pending_final_state": "acked" if acked else "pending",
        "fault_after_application_dispatch": fault_after_dispatch,
    }
    causal = ack_order and fault_after_dispatch
    if scenario == "normal": causal &= metrics["target_first_delivery_count"] == 1 and metrics["target_duplicate_delivery_count"] == 0
    elif scenario == "retry":
        causal &= (metrics["target_first_delivery_count"] == 1 and metrics["target_duplicate_delivery_count"] >= 1 and metrics["target_send_attempt_count"] >= 2 and metrics["target_ack_suppressed_count"] == 1 and not metrics["retry_epoch_incremented"] and metrics["retry_trigger_count"] >= 1 and metrics["retry_success_count"] >= 1)
    elif scenario == "reconnect":
        causal &= (metrics["connection_epoch_incremented"] and reconnect_epoch_event and metrics["pending_count_at_disconnect"] >= 1 and metrics["target_pending_resend_count"] >= 1 and metrics["pending_resend_used_new_epoch"] and metrics["pending_resend_actual_socket_write"] and metrics["target_duplicate_delivery_count"] >= 1 and metrics["reconnect_trigger_count"] >= 1 and metrics["reconnect_success_count"] >= 1)
    else: errors.append("unknown_scenario")
    duplicate_receives = [e for e in matching_receiver if e.get("event_type") == "data_frame_received" and e.get("is_duplicate") is True]
    dedupe_consistent = counts["dedupe_hit"] == counts["data_frame_duplicate_seen"] == len(duplicate_receives)
    causal &= (len(sends) >= 1 and dedupe_consistent and metrics["application_dispatch_started_count_for_target"] == 1 and metrics["application_dispatch_count_for_target"] == 1 and metrics["application_dispatch_failed_count_for_target"] == 0 and metrics["all_required_messages_acked"])
    if not causal: errors.append("causal_order")
    mismatches: list[str] = []
    if summary:
        for key, value in metrics.items():
            if key in summary and summary[key] != value: mismatches.append(key)
    if mismatches: errors.append("summary_mismatch")
    return {"verification_schema_version": "m11.transport_evidence_verification.v1", "status": "verified" if not errors else "failed", "scenario": scenario, "summary_source": "runtime_ledger_reconstruction", "event_summary_matches_reconstruction": not mismatches, "schema_valid": not any(":schema:" in x for x in errors), "sequence_valid": not any(":sequence" in x for x in errors), "runtime_source_valid": not any("event_source" in x for x in errors), "sensitive_content_valid": not any("sensitive" in x for x in errors), "module_hash_valid": hash_ok, "runtime_identity_valid": runtime_ok, "target_identity_valid": not any(x.startswith("target_") or x == "target_manifest" for x in errors), "causal_order_valid": causal, "cross_process_wall_clock_ordering_used": False, "reconstructed_metrics": metrics, "summary_mismatches": mismatches, "violations": sorted(set(errors))}
