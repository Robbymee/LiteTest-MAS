"""V8R2 real-worker orchestration with fail-closed public evidence.

The broker only routes TCP frames.  Each role-specific worker instantiates the
OpenAI-compatible backend locally, which makes a provider request trace a
verifiable OS-process fact rather than a broker-side proxy call.
"""
from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from typing import Any

from llm.openai_compatible import OpenAICompatibleBackend
from memory.gated_shared_memory_v2 import GatedSharedMemoryV2
from runtime.tcp_agent_broker import TcpAgentBroker


CORE_ROLES = ("Planner", "Solver", "Critic")
ALL_ROLES = ("Planner", "Retriever", "Solver", "Critic", "Summarizer")


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def make_v8r2_openai_backend() -> OpenAICompatibleBackend:
    """Create the backend inside a spawned worker from non-secret settings."""
    return OpenAICompatibleBackend(
        os.environ.get("M11_V8R2_LLM_BASE_URL", "http://127.0.0.1:8000/v1"),
        os.environ.get("M11_V8R2_LLM_MODEL", "local-llama31-8b-instruct"),
        timeout_seconds=int(os.environ.get("M11_V8R2_LLM_TIMEOUT_SECONDS", "60")),
        max_retries=0,
    )


def _public_python_check(candidate: str, signature: str, *, repair_fixture: bool) -> dict[str, Any]:
    """Run a public syntax/interface check against the actual Solver text.

    This intentionally does not use an official test, a reference solution, or
    any hidden task material.  The repair fixture has an explicit public marker
    requirement so the Critic-to-Solver causal edge is observable.
    """
    source = candidate.strip()
    source = re.sub(r"^```(?:python)?\s*", "", source, flags=re.IGNORECASE)
    source = re.sub(r"\s*```$", "", source)
    name = signature.split("(", 1)[0].strip()
    try:
        compile(source, "<m11-public-candidate>", "exec")
    except SyntaxError:
        return {"status": "failed", "public_test": "syntax_and_signature", "sanitized_error": "candidate did not compile", "candidate_hash": _hash(candidate)}
    if not re.search(rf"^\s*def\s+{re.escape(name)}\s*\(", source, re.MULTILINE):
        return {"status": "failed", "public_test": "syntax_and_signature", "sanitized_error": "public signature missing", "candidate_hash": _hash(candidate)}
    if repair_fixture and "# M11_PUBLIC_REPAIR_OK" not in source:
        return {"status": "failed", "public_test": "repair_fixture_marker", "sanitized_error": "public repair marker missing", "candidate_hash": _hash(candidate)}
    return {"status": "passed", "public_test": "syntax_and_signature", "sanitized_error": "", "candidate_hash": _hash(candidate)}


@dataclass
class V8R2TaskResult:
    task_id: str
    mode: str
    provider_traces: list[dict[str, Any]]
    executor_observations: list[dict[str, Any]]
    first_candidate_hash: str
    final_candidate_hash: str
    repair_round_count: int
    closed_loop_verified: bool


class V8R2RealAgentRuntime:
    """A batch runtime using real provider calls from independent TCP workers."""

    def __init__(self, *, payload_codec: str, memory: GatedSharedMemoryV2) -> None:
        if payload_codec not in {"json", "canonical_cbor"}:
            raise ValueError("payload_codec must be json or canonical_cbor")
        self.payload_codec = payload_codec
        self.memory = memory
        self.broker = TcpAgentBroker(
            make_v8r2_openai_backend,
            timeout=90.0,
            provider_endpoint_logical_name="local_llama_server",
            action_payload_codec=payload_codec,
        )
        self.pids: dict[str, int] = {}

    def start(self) -> dict[str, int]:
        self.pids = {role: self.broker.start_worker(role) for role in ALL_ROLES}
        return dict(self.pids)

    def _call(self, role: str, prompt: str, parent_message_ids: list[str], state: dict[str, Any], next_action: str) -> tuple[dict[str, Any], dict[str, Any], str]:
        result = self.broker.request(role, prompt, parent_message_ids=parent_message_ids, state=state, next_action=next_action)
        payload = dict(result["payload"])
        trace = dict(result["trace"])
        message_id = str(payload["input_tcp_message_id"])
        return payload, trace, message_id

    def run_task(self, task: dict[str, Any], *, mode: str, repair_fixture: bool = False) -> V8R2TaskResult:
        if mode not in {"text", "protocol"}:
            raise ValueError("mode must be text or protocol")
        task_id, signature = str(task["task_id"]), str(task["public_signature"])
        # The exact public descriptor is shared by both modes.  Encoding is the
        # sole difference: UTF-8 JSON text versus canonical CBOR payload bytes.
        descriptor = {"task_id": task_id, "public_signature": signature, "algorithm_family": task["algorithm_family"], "edge_case_tags": task["edge_case_tags"]}
        state = {"schema": "m11.v8r2.state.v1", "task_id": task_id, "mode": mode, "phase": "planning"}
        traces: list[dict[str, Any]] = []
        parents: list[str] = []
        planner, trace, message_id = self._call("Planner", f"Plan this public task: {descriptor}. Do not use private tests or reference solutions.", parents, state, "retrieve")
        traces.append(trace); parents.append(message_id)
        retriever, trace, message_id = self._call("Retriever", f"Identify public reusable constraints for {descriptor}; do not reveal candidate code.", parents, state, "solve")
        traces.append(trace); parents.append(message_id)
        solver_prompt = f"Write Python code only for public signature {signature}. Use only this public descriptor: {descriptor}."
        if repair_fixture:
            solver_prompt += " This is first repair-fixture attempt: intentionally omit the public marker."
        solver, trace, message_id = self._call("Solver", solver_prompt, parents, state, "execute_public_test")
        traces.append(trace); parents.append(message_id)
        first = str(solver["text"])
        observations = [_public_python_check(first, signature, repair_fixture=repair_fixture)]
        final = first
        repairs = 0
        if observations[-1]["status"] != "passed":
            state = {**state, "phase": "critique", "public_observation": {k: v for k, v in observations[-1].items() if k != "candidate_hash"}}
            critic, trace, message_id = self._call("Critic", f"Use this sanitized public observation to advise a repair: {state['public_observation']}", parents, state, "repair")
            traces.append(trace); parents.append(message_id)
            repair_prompt = f"Revise the Python candidate for {signature} using Critic guidance. Return code only."
            if repair_fixture:
                repair_prompt += " Include exactly the public marker comment '# M11_PUBLIC_REPAIR_OK'."
            repaired, trace, message_id = self._call("Solver", repair_prompt, parents, state, "execute_public_test")
            traces.append(trace); parents.append(message_id)
            final = str(repaired["text"]); repairs = 1
            observations.append(_public_python_check(final, signature, repair_fixture=repair_fixture))
        state = {**state, "phase": "summarize"}
        _, trace, _ = self._call("Summarizer", f"Produce a public reusable strategy summary for {descriptor}; never include candidate code.", parents, state, "write_memory")
        traces.append(trace)
        self.memory.write(
            source_agent="Summarizer", created_at="v8r2-runtime", task_topic=signature,
            summary=f"Public strategy: validate {task['algorithm_family']} boundaries before execution.",
            tags=task["edge_case_tags"], task_type="public_candidate_generation", provenance="public_task_and_sanitized_execution",
            confidence=0.65, success_status="success" if observations[-1]["status"] == "passed" else "failure",
            source_task_id=task_id, algorithm_family=str(task["algorithm_family"]), edge_case_tags=task["edge_case_tags"],
            applicability_conditions=("public signature only", "no hidden or official tests"), reusable_strategy="Use public interface and boundary checks before candidate execution.",
        )
        roles = {trace["role"] for trace in traces}
        closed = repairs == 1 and observations[0]["status"] == "failed" and observations[-1]["status"] == "passed" and "Critic" in roles
        return V8R2TaskResult(task_id, mode, traces, observations, _hash(first), _hash(final), repairs, closed)

    def shutdown(self) -> dict[str, Any]:
        return self.broker.shutdown()
