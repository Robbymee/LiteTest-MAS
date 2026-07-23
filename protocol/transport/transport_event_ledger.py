"""Versioned, non-sensitive runtime transport event ledger."""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "m11.production_transport_event.v1"
EVENT_TYPES = frozenset({
    "pending_message_registered", "data_send_attempt", "pending_message_retry_scheduled",
    "pending_message_resent", "pending_message_acked", "pending_message_failed",
    "connection_opened", "connection_closed", "connection_closed_by_fault_before_ack",
    "connection_epoch_started", "data_frame_received", "data_frame_first_seen",
    "data_frame_duplicate_seen", "dedupe_hit", "application_dispatch_started",
    "application_dispatch_completed", "application_dispatch_failed", "ack_suppressed_by_fault",
    "ack_send_attempt", "ack_send_completed", "ack_received",
})
FORBIDDEN_FIELD_FRAGMENTS = (
    "raw_payload", "request_body", "response_body", "candidate", "memory_text", "prompt",
    "completion", "secret", "token", "password", "private_key", "absolute_path", "ip_address",
)
FORBIDDEN_EXACT_FIELDS = {"payload", "memory", "path", "host", "ip", "pid"}
_IP_ADDRESS = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")


def validate_event(event: dict[str, Any]) -> None:
    if event.get("event_schema_version") != SCHEMA_VERSION:
        raise ValueError("unknown event schema version")
    if event.get("event_type") not in EVENT_TYPES:
        raise ValueError("unknown transport event type")
    if event.get("event_source") != "runtime":
        raise ValueError("transport events must be runtime generated")
    for key, value in event.items():
        lowered = key.lower()
        if lowered in FORBIDDEN_EXACT_FIELDS or any(part in lowered for part in FORBIDDEN_FIELD_FRAGMENTS):
            raise ValueError("sensitive transport event field")
        if isinstance(value, str) and ("\\\\" in value or ":\\" in value):
            raise ValueError("absolute path in transport event")
        if isinstance(value, str) and _IP_ADDRESS.search(value):
            raise ValueError("IP address in transport event")
    for key in ("process_role", "session_id_hash", "monotonic_ns"):
        if key not in event:
            raise ValueError(f"missing required event field: {key}")
    if not isinstance(event["monotonic_ns"], int):
        raise ValueError("monotonic_ns must be int")


class TransportEventLedger:
    """Thread-safe, explicitly opted-in JSONL sink with writer-owned sequence."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path
        self._lock = threading.Lock()
        self._sequence = 0
        self._closed = False

    def append(self, event: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            if self._closed:
                raise RuntimeError("transport event ledger is closed")
            safe = dict(event)
            safe.setdefault("event_schema_version", SCHEMA_VERSION)
            safe.setdefault("event_source", "runtime")
            safe.setdefault("monotonic_ns", time.monotonic_ns())
            self._sequence += 1
            safe["monotonic_sequence"] = self._sequence
            validate_event(safe)
            if self.path is not None:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                encoded = json.dumps(safe, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
                with self.path.open("a", encoding="utf-8", newline="\n") as handle:
                    handle.write(encoded + "\n")
                    handle.flush()
            return safe

    def close(self) -> None:
        with self._lock:
            self._closed = True
