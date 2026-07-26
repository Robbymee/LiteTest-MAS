"""Portable V8R3 real-worker runtime with state and Memory evidence."""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import asdict, dataclass
from typing import Any

from memory.gated_shared_memory_v2 import GatedSharedMemoryV2
from runtime.tcp_agent_broker import TcpAgentBroker
from runtime.v8r2_real_agent_runtime import make_v8r2_openai_backend
from runtime.v8r2_windows_formal_runtime import run_public_executor, sanitize_memory
from state.vector_v2 import StateVectorV2


def _sha(value: Any) -> str:
    data = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _state_public(value: StateVectorV2) -> dict[str, Any]:
    return {
        "phase": value.phase, "source_role": value.source_role, "target_role": value.target_role,
        "progress_code": value.progress_code, "artifact_flags": value.artifact_flags,
        "error_code": value.error_code, "retry_count": value.retry_count,
        "confidence": value.confidence, "state_reference": value.state_reference,
        "memory_reference_count": value.memory_reference_count,
    }


@dataclass
class V8R3TaskResult:
    task_id: str
    family_id: str
    first_passed: bool
    final_passed: bool
    solver_attempts: int
    repair_attempted: bool
    repair_succeeded: bool
    invalid_output: bool
    executor_results: list[dict[str, Any]]
    provider_traces: list[dict[str, Any]]
    logical_messages: list[dict[str, Any]]
    state_lifecycle: list[dict[str, Any]]
    memory_audit: dict[str, Any]
    elapsed_seconds: float


class V8R3Runtime:
    """One group-scoped real TCP runtime; persisted artifacts are hash-only."""

    def __init__(self, *, group: str, config: dict[str, Any], memory: GatedSharedMemoryV2 | None) -> None:
        self.group, self.config, self.memory = group, config, memory
        self.broker = TcpAgentBroker(make_v8r2_openai_backend, timeout=90, provider_endpoint_logical_name="local_llama_server", action_payload_codec=config["transport"])
        self.sequence = 0
        self.state_registry: dict[str, bytes] = {}

    def start(self) -> dict[str, int]:
        return {role: self.broker.start_worker(role) for role in ("Planner", "Retriever", "Solver", "Critic", "Summarizer")}

    def _logical(self, *, task_id: str, role: str, stage: str, parents: list[str], inputs: dict[str, Any]) -> dict[str, Any]:
        logical = {"action": stage, "task_id": task_id, "role": role, "inputs": inputs, "capability_id": "m11.v8r3.generate.v1", "parent_message_ids": list(parents), "sequence_id": self.sequence}
        logical["logical_payload_sha256"] = _sha(logical)
        logical["semantic_input_sha256"] = _sha({"action": stage, "task_id": task_id, "role": role, "inputs": inputs, "capability_id": "m11.v8r3.generate.v1"})
        self.sequence += 1
        return logical

    def _call(self, *, task_id: str, role: str, stage: str, prompt: str, parents: list[str], logical: list[dict[str, Any]], inputs: dict[str, Any]) -> tuple[str, dict[str, Any], str]:
        obj = self._logical(task_id=task_id, role=role, stage=stage, parents=parents, inputs=inputs)
        started = time.perf_counter()
        response = self.broker.request(role, prompt, parent_message_ids=parents, state={"logical_action": obj, "group": self.group}, next_action=stage)
        elapsed = time.perf_counter() - started
        payload, trace = dict(response["payload"]), dict(response["trace"])
        route = self.broker.route_trace[-1]
        logical.append({"task_id": task_id, "role": role, "stage": stage, "message_type": "ACTION", "sequence_id": obj["sequence_id"], "logical_payload_sha256": obj["logical_payload_sha256"], "semantic_input_sha256": obj["semantic_input_sha256"], "parent_message_ids": list(parents), "elapsed_seconds": elapsed, "actual_bytes_written": route["sender_bytes"]})
        trace["elapsed_seconds"] = elapsed
        return str(payload["text"]), trace, str(payload["input_tcp_message_id"])

    def _emit_state(self, *, lifecycle: list[dict[str, Any]], value: StateVectorV2, usage: str) -> str:
        raw = value.encode(); state_hash = _sha(raw)
        lifecycle.extend([
            {"event": "created", "state_hash": state_hash, "state_reference": value.state_reference, "bytes": len(raw), "equivalent_text_bytes": value.equivalent_text_state_bytes(), "usage": usage},
            {"event": "registered", "state_hash": state_hash, "state_reference": value.state_reference},
            {"event": "sent", "state_hash": state_hash, "source_role": value.source_role, "target_role": value.target_role, "bytes": len(raw)},
        ])
        self.state_registry[value.state_reference] = raw
        return value.state_reference

    def _resolve_state(self, *, lifecycle: list[dict[str, Any]], reference: str, expected_target: str, usage: str) -> dict[str, Any]:
        raw = self.state_registry[reference]; state_hash = _sha(raw)
        lifecycle.append({"event": "received", "state_hash": state_hash, "state_reference": reference, "target_role": expected_target})
        decoded = StateVectorV2.decode(raw)
        if decoded.target_role != expected_target:
            raise ValueError("state target role mismatch")
        lifecycle.extend([
            {"event": "resolved", "state_hash": state_hash, "state_reference": reference},
            {"event": "validated", "state_hash": state_hash, "state_reference": reference, "wire_bytes": len(raw)},
            {"event": usage, "state_hash": state_hash, "state_reference": reference, "decision_effect": "public structured state appended to action inputs"},
        ])
        return _state_public(decoded)

    def run_task(self, task: dict[str, Any], *, family_id: str, family_index: int) -> V8R3TaskResult:
        started = time.perf_counter(); task_id = task["task_id"]; parents: list[str] = []; traces: list[dict[str, Any]] = []; logical: list[dict[str, Any]] = []; lifecycle: list[dict[str, Any]] = []
        common = {"task_id": task_id, "signature": task["signature"], "description": task["description"], "family_id": family_id, "family_index": family_index}
        plan, trace, message_id = self._call(task_id=task_id, role="Planner", stage="plan", prompt=f"Plan only from this public task: {common}. No code.", parents=parents, logical=logical, inputs=common)
        del plan; traces.append(trace); parents.append(message_id)
        state_for_retriever: dict[str, Any] | None = None
        if self.config["state_enabled"]:
            ref = self._emit_state(lifecycle=lifecycle, value=StateVectorV2(phase="planning", source_role="planner", target_role="retriever", progress_code=family_index, artifact_flags=1, confidence=.5, state_reference=f"v3r{family_index}_{task_id.rsplit(':', 1)[1]}"[:16]), usage="state_used_in_retrieval")
            state_for_retriever = self._resolve_state(lifecycle=lifecycle, reference=ref, expected_target="retriever", usage="state_used_in_retrieval")
        retrieved: list[Any] = []
        if self.memory is not None:
            retrieved = self.memory.retrieve(task_id=task_id, topic=task["description"], tags=task["edge_case_tags"], task_type="public_candidate_generation")
        retriever_inputs = {**common, "state": state_for_retriever, "retrieved_memory_ids": [record.memory_id for record in retrieved]}
        _, trace, message_id = self._call(task_id=task_id, role="Retriever", stage="retrieve", prompt=f"Retrieve public reusable constraints for {retriever_inputs}; return no code.", parents=parents, logical=logical, inputs=retriever_inputs)
        traces.append(trace); parents.append(message_id)
        state_for_solver: dict[str, Any] | None = None
        if self.config["state_enabled"]:
            ref = self._emit_state(lifecycle=lifecycle, value=StateVectorV2(phase="generation", source_role="retriever", target_role="solver", progress_code=family_index, artifact_flags=2, confidence=.65, state_reference=f"v3s{family_index}_{task_id.rsplit(':', 1)[1]}"[:16], memory_reference_count=len(retrieved)), usage="state_used_in_solver")
            state_for_solver = self._resolve_state(lifecycle=lifecycle, reference=ref, expected_target="solver", usage="state_used_in_solver")
        memory_block = [{"memory_id": record.memory_id, "algorithm_family": record.algorithm_family, "reusable_strategy": record.reusable_strategy} for record in retrieved]
        if self.memory is not None and retrieved:
            self.memory.record_injection(count=len(retrieved), token_estimate=sum(record.token_count for record in retrieved))
        solver_inputs = {**common, "state": state_for_solver, "memory": memory_block}
        first, trace, message_id = self._call(task_id=task_id, role="Solver", stage="solve_attempt_1", prompt=f"Write Python code only. Public task: {common}. Structured state: {state_for_solver}. Public reusable memory: {memory_block}", parents=parents, logical=logical, inputs=solver_inputs)
        traces.append(trace); parents.append(message_id)
        observations = [run_public_executor(first, task)]; final = first; attempts = 1; repair = False
        if not observations[-1]["passed"]:
            # The Executor persists the exact public failure classification in
            # its own evidence.  Role prompts only receive the frozen,
            # transport-independent fact that the first candidate failed; this
            # keeps Text/CBOR logical action inputs identical and prevents
            # test-specific details from leaking into a Critic prompt.
            critic_inputs = {**common, "first_attempt_status": "public_executor_failed", "state": state_for_solver}
            _, trace, message_id = self._call(task_id=task_id, role="Critic", stage="critic", prompt=f"Give high-level public repair advice only, no code. The first public candidate failed: {critic_inputs}", parents=parents, logical=logical, inputs=critic_inputs)
            traces.append(trace); parents.append(message_id)
            final, trace, message_id = self._call(task_id=task_id, role="Solver", stage="solve_attempt_2", prompt=f"Revise Python code only for {common['signature']}; use the public Critic advice and structured state.", parents=parents, logical=logical, inputs={**solver_inputs, "repair": True})
            traces.append(trace); parents.append(message_id); attempts = 2; repair = True; observations.append(run_public_executor(final, task))
        final_passed = bool(observations[-1]["passed"])
        summary_text, trace, _ = self._call(task_id=task_id, role="Summarizer", stage="summarize", prompt=f"Give one concise public reusable strategy sentence for completed task {common}; no code, paths, tests, credentials, or traceback.", parents=parents, logical=logical, inputs={**common, "result": "success" if final_passed else "failure"})
        traces.append(trace)
        if self.memory is not None:
            for record in retrieved:
                self.memory.reuse(record.memory_id, task_id=task_id, task_success=final_passed)
            if final_passed:
                # The actual response remains private; the sanitizer gates its
                # concise public strategy before it can enter shared Memory.
                clean = sanitize_memory(summary_text)
                if clean:
                    self.memory.write(source_agent="Summarizer", created_at="v8r3-formal", task_topic=task["description"], summary=clean, tags=task["edge_case_tags"], task_type="public_candidate_generation", provenance="real_summarizer_public_only", confidence=.65, success_status="success", source_task_id=task_id, algorithm_family=task["algorithm_family"], edge_case_tags=task["edge_case_tags"], applicability_conditions=("same family", "prior completed task only"), reusable_strategy=clean, source_result="success", summarizer_request_sha256=trace["prompt_hash"], summarizer_response_sha256=trace["output_hash"], sanitization_status="accepted")
        audit = {"task_id": task_id, "family_id": family_id, "family_index": family_index, "retrieved_memory_ids": [record.memory_id for record in retrieved], "retrieved_source_task_ids": [record.source_task_id for record in retrieved], "memory_injected": bool(retrieved), "future_task_blindness_valid": all(record.source_task_id != task_id for record in retrieved), "state_solver_used": any(item["event"] == "state_used_in_solver" for item in lifecycle)}
        return V8R3TaskResult(task_id, family_id, bool(observations[0]["passed"]), final_passed, attempts, repair, repair and final_passed, not final_passed, observations, traces, logical, lifecycle, audit, time.perf_counter() - started)

    def shutdown(self) -> dict[str, Any]:
        return self.broker.shutdown()
