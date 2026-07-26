"""Scoped V3 registry with auditable hashes and session-local short IDs."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any


_BLOCKED = {
    "hidden_reference_tests", "official_tests", "private", "candidate_code", "raw_response",
    "canonical_solution", "reference_solution", "expected_output", "private_traceback",
    "api_key", "authorization",
}


def canonical(value: Any) -> str:
    """Return stable public JSON used for hashes and semantic comparisons."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def public_value(value: Any) -> None:
    """Reject private keys and content before session registration or prompting."""
    if isinstance(value, dict):
        for key, item in value.items():
            if any(blocked in str(key).lower() for blocked in _BLOCKED):
                raise ValueError("unsafe V3 field")
            public_value(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            public_value(item)
    elif isinstance(value, str) and any(blocked in value.lower() for blocked in _BLOCKED):
        raise ValueError("unsafe V3 content")


@dataclass(frozen=True)
class RegisteredReference:
    """A complete audit hash paired with the compact data-plane ID."""

    audit_id: str
    short_id: int
    value: Any
    registration_bytes: int


class SessionRegistry:
    """Store public values inside one experiment scope and track receiver knowledge."""

    def __init__(self, *, scope: tuple[str, str, int, str]) -> None:
        self.scope = scope
        self._by_hash: dict[str, RegisteredReference] = {}
        self._by_short: dict[int, RegisteredReference] = {}
        self._known_by_receiver: dict[str, set[int]] = {}
        self._next_id = 1
        self.reference_registration_bytes = 0
        self.unknown_reference_count = 0

    def register(self, namespace: str, value: Any, *, receiver: str | None = None) -> tuple[RegisteredReference, bool]:
        """Register a public value once per sequence and return global novelty."""
        if not namespace or self._next_id > 0xFFFF:
            raise ValueError("invalid V3 registry namespace or capacity")
        public_value(value)
        audit_id = namespace + "_" + hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()
        registered = self._by_hash.get(audit_id)
        global_novel = registered is None
        if registered is None:
            encoded = canonical({"id": audit_id, "value": value}).encode("utf-8")
            registered = RegisteredReference(audit_id, self._next_id, value, len(encoded))
            self._next_id += 1
            self._by_hash[audit_id] = registered
            self._by_short[registered.short_id] = registered
            self.reference_registration_bytes += registered.registration_bytes
        if receiver is not None:
            self.mark_known(registered.short_id, receiver=receiver)
        return registered, global_novel

    def resolve(self, short_id: int, *, receiver: str) -> Any:
        """Resolve only a reference known by the target receiver."""
        reference = self._by_short.get(short_id)
        if reference is None or short_id not in self._known_by_receiver.get(receiver, set()):
            self.unknown_reference_count += 1
            raise ValueError("unknown or cross-scope V3 reference")
        return reference.value

    def is_known(self, short_id: int, *, receiver: str) -> bool:
        """Return whether a receiver has already received the short reference."""
        return short_id in self._known_by_receiver.get(receiver, set())

    def mark_known(self, short_id: int, *, receiver: str) -> None:
        """Record that an actual wire message carried this short reference."""
        if short_id not in self._by_short:
            self.unknown_reference_count += 1
            raise ValueError("unknown V3 reference")
        self._known_by_receiver.setdefault(receiver, set()).add(short_id)
