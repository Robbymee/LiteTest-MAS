"""V3 control/data separation built on binary frames and local resolution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from protocol.binary_frame import BinaryActionFrame, frame_from_ids
from protocol.session_registry import SessionRegistry, canonical, public_value
from runtime.prompt_compiler import semantic_hash
from state.delta_vector_v3 import DeltaStateCodec, StatePacket


@dataclass(frozen=True)
class V3Transmission:
    """Auditable control and data-plane bytes for one V3 action."""

    control: tuple[bytes, ...]
    frame: bytes | None
    state_packet: StatePacket | None
    semantic_hash: str


class CompactProtocolV3:
    """Maintain one scoped session and compile references into semantic actions."""

    def __init__(self, *, scope: tuple[str, str, int, str]) -> None:
        self.registry = SessionRegistry(scope=scope)
        self.state = DeltaStateCodec()
        self._handshake_sent = False
        self.handshake_count = 0
        self.handshake_bytes = 0
        self.repeated_context_bytes = 0
        self.deduplicated_context_bytes = 0
        self._receiver_state: dict[str, Any] | None = None

    def begin_sequence(self) -> bytes:
        """Send the V3 control-plane capability declaration once."""
        if self._handshake_sent:
            raise ValueError("V3 handshake already sent")
        payload = canonical({"version": "compact_protocol_v3", "capability": "execute", "schema": "semantic-v1"}).encode("utf-8")
        self._handshake_sent = True
        self.handshake_count = 1
        self.handshake_bytes = len(payload)
        return payload

    def transmit(
        self,
        *,
        receiver: str,
        task: dict[str, Any],
        state: dict[str, Any],
        memory: list[dict[str, Any]],
        novelty_gate: bool,
    ) -> V3Transmission:
        """Register novel values, send a compact frame, and preserve semantics."""
        if not self._handshake_sent:
            raise ValueError("V3 handshake required")
        semantic = {"task": task, "state": state, "memory": memory}
        public_value(semantic)
        control: list[bytes] = []
        task_ref, task_novel = self.registry.register("task", task, receiver=receiver)
        capability_ref, capability_novel = self.registry.register("capability", {"name": "execute"}, receiver=receiver)
        memory_refs = []
        for item in memory:
            reference, novel = self.registry.register("memory", item, receiver=receiver)
            memory_refs.append(reference.short_id)
            if novel or not novelty_gate:
                control.append(canonical({"register": reference.audit_id, "value": item}).encode("utf-8"))
        for reference, novel in ((task_ref, task_novel), (capability_ref, capability_novel)):
            if novel or not novelty_gate:
                control.append(canonical({"register": reference.audit_id, "value": reference.value}).encode("utf-8"))
        packet = self.state.encode(state)
        if novelty_gate and not task_novel:
            self.deduplicated_context_bytes += len(canonical(task).encode("utf-8"))
        else:
            self.repeated_context_bytes += len(canonical(task).encode("utf-8"))
        frame = frame_from_ids(
            sender_id=1,
            receiver_id=2,
            capability_id=capability_ref.short_id,
            task_ref=task_ref.short_id,
            state_ref=packet.sequence if packet is not None else 0,
            memory_refs=memory_refs if not novelty_gate or memory else (),
            flags=int(packet is not None),
        ).encode()
        return V3Transmission(tuple(control), frame, packet, semantic_hash(semantic))

    def resolve(self, transmission: V3Transmission, *, receiver: str) -> dict[str, Any]:
        """Resolve local IDs without exposing control frames to the LLM prompt."""
        if transmission.frame is None:
            raise ValueError("missing V3 action frame")
        frame = BinaryActionFrame.decode(transmission.frame)
        task = self.registry.resolve(frame.task_ref, receiver=receiver)
        self.registry.resolve(frame.capability_id, receiver=receiver)
        if transmission.state_packet is not None:
            self._receiver_state = self.state.decode(transmission.state_packet.payload)
        state = self._receiver_state
        memory = [self.registry.resolve(reference, receiver=receiver) for reference in frame.memory_refs]
        return {"task": task, "state": state, "memory": memory}
