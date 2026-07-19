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
    diagnostics: tuple[dict[str, Any], ...] = ()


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
        diagnostics: list[dict[str, Any]] = []
        task_ref, task_novel = self.registry.register("task", task)
        capability_ref, capability_novel = self.registry.register("capability", {"name": "execute"})
        memory_refs = []
        for item in memory:
            reference, novel = self.registry.register("memory", item)
            already_known = self.registry.is_known(reference.short_id, receiver=receiver)
            memory_refs.append(reference.short_id)
            registration_required = novel and not already_known
            payload = canonical({"register": reference.audit_id, "value": item}).encode("utf-8") if registration_required else b""
            if registration_required:
                control.append(payload)
            self.registry.mark_known(reference.short_id, receiver=receiver)
            diagnostics.append({
                "message_type": "registration" if registration_required else "reference",
                "sender": "Registry",
                "receiver": receiver,
                "reference_type": "memory",
                "reference_id": reference.short_id,
                "registration_required": registration_required,
                "receiver_already_known": already_known,
                "actual_wire_bytes": len(payload),
                "control_plane_bytes": len(payload),
                "data_plane_bytes": 0,
                "duplicate_registration_bytes": 0,
                "sequence_registry_hit": not novel,
            })
        for reference, novel in ((task_ref, task_novel), (capability_ref, capability_novel)):
            already_known = self.registry.is_known(reference.short_id, receiver=receiver)
            reference_type = reference.audit_id.split("_", 1)[0]
            registration_required = novel and not already_known
            payload = canonical({"register": reference.audit_id, "value": reference.value}).encode("utf-8") if registration_required else b""
            if registration_required:
                control.append(payload)
            self.registry.mark_known(reference.short_id, receiver=receiver)
            diagnostics.append({
                "message_type": "registration" if registration_required else "reference",
                "sender": "Registry",
                "receiver": receiver,
                "reference_type": reference_type,
                "reference_id": reference.short_id,
                "registration_required": registration_required,
                "receiver_already_known": already_known,
                "actual_wire_bytes": len(payload),
                "control_plane_bytes": len(payload),
                "data_plane_bytes": 0,
                "duplicate_registration_bytes": 0 if registration_required else reference.registration_bytes,
                "sequence_registry_hit": not novel,
            })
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
        frame_memory_refs = memory_refs if not novelty_gate or memory else ()
        for reference_id in (capability_ref.short_id, task_ref.short_id, *frame_memory_refs):
            self.registry.mark_known(reference_id, receiver=receiver)
        diagnostics.append({
            "message_type": "action_frame",
            "sender": "Planner",
            "receiver": receiver,
            "reference_type": "action",
            "reference_id": 0,
            "registration_required": False,
            "receiver_already_known": True,
            "actual_wire_bytes": len(frame),
            "control_plane_bytes": 0,
            "data_plane_bytes": len(frame),
            "duplicate_registration_bytes": 0,
            "sequence_registry_hit": True,
        })
        if packet is not None:
            diagnostics.append({
                "message_type": "state_full" if packet.is_full else "state_delta",
                "sender": "Planner",
                "receiver": receiver,
                "reference_type": "state",
                "reference_id": packet.sequence,
                "registration_required": False,
                "receiver_already_known": False,
                "actual_wire_bytes": len(packet.payload),
                "control_plane_bytes": 0,
                "data_plane_bytes": len(packet.payload),
                "duplicate_registration_bytes": 0,
                "sequence_registry_hit": False,
            })
        return V3Transmission(tuple(control), frame, packet, semantic_hash(semantic), tuple(diagnostics))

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
