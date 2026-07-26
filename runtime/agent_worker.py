from __future__ import annotations

import hashlib
import json
import os
from multiprocessing.connection import Connection
from typing import Any

from llm.models import LLMMessage, LLMRequest
from runtime.provider_request_trace import ProviderRequestTrace, utc_now


def _hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def agent_worker_main(role: str, agent_id: str, conn: Connection, backend_factory: Any, provider_endpoint_logical_name: str = "local-llama31-8b-instruct") -> None:
    """Process-local Agent worker.

    The worker receives public prompts over a process connection, calls
    backend.generate() inside this OS process, and returns a trace. The broker
    must not call the provider on behalf of the worker.
    """
    started_at = utc_now()
    backend = backend_factory()
    while True:
        message = conn.recv()
        if message.get("type") == "shutdown":
            break
        prompt = str(message["prompt"])
        parent = message.get("parent_request_id")
        request = LLMRequest((LLMMessage("system", f"You are {role}."), LLMMessage("user", prompt)), backend.model, temperature=0, max_tokens=256, seed=42, metadata={"m11_role": role, "agent_id": agent_id})
        response = backend.generate(request)
        payload = {"text": response.text, "role": role}
        usage = response.usage
        trace = ProviderRequestTrace(
            worker_id=f"{agent_id}-{os.getpid()}",
            agent_id=agent_id,
            role=role,
            pid=os.getpid(),
            process_start_time=started_at,
            provider_endpoint_logical_name=provider_endpoint_logical_name,
            request_id=response.request_id,
            parent_request_id=str(parent) if parent else None,
            input_message_ids=list(message.get("input_message_ids", [])),
            input_state_hash=_hash(message.get("state", {})),
            prompt_hash=hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
            provider_prompt_tokens=usage.prompt_tokens if usage.usage_available else "unavailable",
            provider_completion_tokens=usage.completion_tokens if usage.usage_available else "unavailable",
            output_hash=_hash(payload),
            state_update_hash=_hash({"last_request_id": response.request_id}),
            next_action=str(message.get("next_action", "")),
        )
        conn.send({"payload": payload, "trace": trace.as_dict()})
    conn.close()
