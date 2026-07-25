from __future__ import annotations

import hashlib
import json
import os
import socket
from multiprocessing.connection import Connection
from typing import Any
from pathlib import Path

from llm.models import LLMMessage, LLMRequest
from protocol.transport.base import TransportMessage
from protocol.transport.application_ack import ApplicationAckSession, message_requires_ack
from protocol.transport.transport_event_ledger import TransportEventLedger
from protocol.transport.tcp_socket import TcpSocketTransport
from runtime.provider_request_trace import ProviderRequestTrace, utc_now


def _json_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")


def _from_json(payload: bytes) -> dict[str, Any]:
    return json.loads(payload.decode("utf-8"))


def _encode_body(value: dict[str, Any], codec: str) -> bytes:
    if codec == "json":
        return _json_bytes(value)
    if codec == "canonical_cbor":
        from protocol.codec.canonical_cbor import CanonicalCborCodec
        return CanonicalCborCodec().encode(value)
    raise ValueError(f"unsupported payload codec: {codec}")


def _decode_body(payload: bytes, codec: str) -> dict[str, Any]:
    if codec == "json":
        return _from_json(payload)
    if codec == "canonical_cbor":
        from protocol.codec.canonical_cbor import CanonicalCborCodec
        value = CanonicalCborCodec().decode(payload)
        if not isinstance(value, dict):
            raise ValueError("canonical CBOR body must decode to an object")
        return value
    raise ValueError(f"unsupported payload codec: {codec}")


def _hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def tcp_agent_worker_main(
    role: str,
    agent_id: str,
    control: Connection,
    backend_factory: Any,
    provider_endpoint_logical_name: str = "mock-provider",
    ack_enabled: bool = True,
    ack_fault_injection: dict[str, Any] | None = None,
    receiver_ledger_path: str | None = None,
    action_payload_codec: str = "json",
) -> None:
    """Role-specific worker that receives all task messages over TCP.

    The control pipe is only used to report the listen port and final lifecycle
    status. Provider requests are created inside this process after a TCP frame
    has been received and decoded.
    """

    started_at = utc_now()
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)
    listener.settimeout(10)
    port = listener.getsockname()[1]
    control.send({"type": "listening", "role": role, "pid": os.getpid(), "port": port})
    ack_session = ApplicationAckSession(session_id=f"m11-production-{role}", process_role=f"worker-{role}", fault_injection=ack_fault_injection or {}, event_ledger=TransportEventLedger(Path(receiver_ledger_path)) if receiver_ledger_path else None, application_payload_codec=action_payload_codec)
    backend = backend_factory()
    local_state: dict[str, Any] = {"role": role, "seen_messages": 0}
    deferred_responses: dict[str, TransportMessage] = {}
    transport: TcpSocketTransport | None = None
    all_receipts: list[dict[str, Any]] = []
    connection_epoch = -1
    shutdown_requested = False
    try:
        while not shutdown_requested:
            conn, _ = listener.accept()
            connection_epoch += 1
            ack_session.connection_epoch = connection_epoch
            transport = TcpSocketTransport(conn, connection_id=f"worker-{role}-{port}-epoch-{connection_epoch}", peer_pid=None)
            ack_session._event(event_type="connection_opened", sender_role="broker", receiver_role=role.lower(), connection_epoch=connection_epoch, fault_scenario_id="none", wire_byte_count=0)
            ack_session._event(event_type="connection_epoch_started", sender_role="broker", receiver_role=role.lower(), connection_epoch=connection_epoch, fault_scenario_id="none", wire_byte_count=0)
            while True:
                try:
                    if ack_enabled:
                        delivery = ack_session.receive_data(transport)
                        message, duplicate = delivery.message, delivery.duplicate
                        received = delivery
                    else:
                        received = transport.receive_frame()
                        duplicate = False
                except (ConnectionError, OSError):
                    ack_session._event(event_type="connection_closed", sender_role="broker", receiver_role=role.lower(), connection_epoch=connection_epoch, close_reason="peer_closed", wire_byte_count=0)
                    all_receipts.extend({**receipt.as_dict(), "receipt_direction": "send"} for receipt in transport.receipts)
                    all_receipts.extend(transport.receive_receipts)
                    transport.close()
                    transport = None
                    break
                message = received.message
                codec = action_payload_codec if message.message_type in {"ACTION", "STATE", "MEMORY"} else "json"
                body = _decode_body(message.payload, codec)
                if message.message_type == "SHUTDOWN":
                    transport.send(
                        TransportMessage(
                            f"{agent_id}-shutdown-ack",
                            "SHUTDOWN_ACK",
                            agent_id,
                            "broker",
                            _json_bytes({"status": "closed", "role": role}),
                        )
                    )
                    shutdown_requested = True
                    break
                if message.message_type in {"HELLO", "CAPABILITY_REGISTRATION"}:
                    ack_type = "HELLO_ACK" if message.message_type == "HELLO" else "REGISTRATION_ACK"
                    transport.send(
                        TransportMessage(
                            f"{agent_id}-{ack_type.lower()}",
                            ack_type,
                            agent_id,
                            "broker",
                            _json_bytes({"ack_for": message.message_id, "role": role, "pid": os.getpid()}),
                        )
                    )
                    continue
                if message.message_type not in {"ACTION", "STATE", "MEMORY"}:
                    transport.send(
                        TransportMessage(
                            f"{agent_id}-error",
                            "ERROR",
                            agent_id,
                            "broker",
                            _json_bytes({"error": "unsupported_message_type", "message_type": message.message_type}),
                        )
                    )
                    continue

                prompt = str(body.get("prompt", ""))
                if duplicate:
                    if ack_enabled:
                        if ack_session.acknowledge_after_dispatch(transport, delivery):
                            deferred = deferred_responses.pop(delivery.message_id, None)
                            if deferred is not None:
                                ack_session.send_message(transport, deferred)
                    continue
                parent_message_ids = list(body.get("parent_message_ids", []))
                state = dict(body.get("state", {}))
                request = LLMRequest(
                    (LLMMessage("system", f"You are {role}."), LLMMessage("user", prompt)),
                    backend.model,
                    temperature=0,
                    max_tokens=256,
                    seed=42,
                    metadata={"m11_role": role, "agent_id": agent_id, "transport_message_id": message.message_id},
                )
                ack_session.dispatch_started(delivery)
                try:
                    response = backend.generate(request)
                except Exception:
                    ack_session._event(event_type="application_dispatch_failed", message_id=delivery.message_id, payload_hash=delivery.payload_hash, sender_role=message.sender_id, receiver_role=message.receiver_id, logical_message_type=message.message_type, connection_epoch=delivery.connection_epoch, dispatch_index=ack_session.application_dispatch[delivery.message_id], wire_byte_count=0)
                    raise
                ack_session.dispatch_completed(delivery)
                local_state["seen_messages"] += 1
                local_state["last_request_id"] = response.request_id
                usage = response.usage
                output_payload = {
                    "role": role,
                    "agent_id": agent_id,
                    "text": response.text,
                    "parent_message_ids": parent_message_ids + [message.message_id],
                    "input_tcp_message_id": message.message_id,
                    "local_state_hash": _hash(local_state),
                }
                trace = ProviderRequestTrace(
                    worker_id=f"{agent_id}-{os.getpid()}",
                    agent_id=agent_id,
                    role=role,
                    pid=os.getpid(),
                    process_start_time=started_at,
                    provider_endpoint_logical_name=provider_endpoint_logical_name,
                    request_id=response.request_id,
                    parent_request_id=str(body.get("parent_request_id") or "") or None,
                    input_message_ids=parent_message_ids + [message.message_id],
                    input_state_hash=_hash(state),
                    prompt_hash=hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                    provider_prompt_tokens=usage.prompt_tokens if usage.usage_available else "unavailable",
                    provider_completion_tokens=usage.completion_tokens if usage.usage_available else "unavailable",
                    output_hash=_hash(output_payload),
                    state_update_hash=_hash(local_state),
                    next_action=str(body.get("next_action", "")),
                ).as_dict()
                response_message = TransportMessage(
                    f"{agent_id}-response-{local_state['seen_messages']}",
                    "ACTION",
                    agent_id,
                    "broker",
                    _encode_body({"payload": output_payload, "trace": trace}, action_payload_codec),
                )
                if ack_enabled:
                    deferred_responses[delivery.message_id] = response_message
                    try:
                        acknowledged = ack_session.acknowledge_after_dispatch(transport, delivery)
                    except (ConnectionError, OSError):
                        transport.close()
                        break
                    if acknowledged:
                        ack_session.send_message(transport, deferred_responses.pop(delivery.message_id))
                else:
                    transport.send(response_message)
    finally:
        if transport:
            all_receipts.extend({**receipt.as_dict(), "receipt_direction": "send"} for receipt in transport.receipts)
            all_receipts.extend(transport.receive_receipts)
        control.send({"type": "exited", "role": role, "pid": os.getpid(), "receipts": all_receipts, "ack_summary": ack_session.summary() if ack_enabled else {}})
        if transport:
            ack_session._event(event_type="connection_closed", sender_role="broker", receiver_role=role.lower(), connection_epoch=max(connection_epoch, 0), close_reason="normal_shutdown", wire_byte_count=0)
            transport.close()
        listener.close()
        control.close()
