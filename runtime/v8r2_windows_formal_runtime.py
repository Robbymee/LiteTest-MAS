"""Windows-only V8R2 formal orchestration; public artifacts are hash-only."""
from __future__ import annotations

import hashlib
import re
import time
from dataclasses import asdict, dataclass
from typing import Any

from memory.gated_shared_memory_v2 import GatedSharedMemoryV2
from runtime.tcp_agent_broker import TcpAgentBroker
from runtime.v8r2_real_agent_runtime import make_v8r2_openai_backend
from sandbox.restricted_subprocess import RestrictedSubprocessSandbox


def sha(value: str | bytes) -> str:
    return hashlib.sha256(value if isinstance(value, bytes) else value.encode("utf-8")).hexdigest()


def candidate_source(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:python)?\s*", "", text, flags=re.I)
    return re.sub(r"\s*```$", "", text)


def public_output_hash(text: str) -> str:
    """Hash sandbox output after removing per-run temporary path material."""
    normalized = re.sub(r'(?:<abs-path>)?[^"\n]*candidate_test\.py', '<sandbox>/candidate_test.py', text)
    return sha(normalized)


def run_public_executor(candidate: str, task: dict[str, Any]) -> dict[str, Any]:
    source = candidate_source(candidate)
    assertions = "\n".join(task["assertions"])
    result = RestrictedSubprocessSandbox().run_python(source + "\n\n" + assertions + "\nprint('PUBLIC_TEST_OK')\n")
    passed = result.status == "passed" and "PUBLIC_TEST_OK" in result.stdout
    failure_code = "" if passed else (result.blocked_reason or "public_assertion_failed")
    return {
        "task_id": task["task_id"], "test_id": f"public:{task['task_id']}", "test_version": "m11.v8r2.public_executor.v1",
        "test_source": "public", "passed": passed, "failure_code": failure_code,
        "failure_summary": "" if passed else "public executor assertion or sandbox failure",
        "candidate_sha256": sha(candidate), "stdout_sha256": public_output_hash(result.stdout), "stderr_sha256": public_output_hash(result.stderr),
    }


def sanitize_memory(text: str) -> str | None:
    value = " ".join(text.strip().split())[:280]
    blocked = ("def ", "```", "hidden", "official", "reference", "traceback", "api_key", "authorization", "password", "\\", "/home/", "c:\\")
    if not value or any(item in value.lower() for item in blocked):
        return None
    return value


@dataclass
class FormalTaskResult:
    task_id: str
    final_passed: bool
    first_passed: bool
    solver_attempts: int
    invalid_output: bool
    repair_attempted: bool
    repair_succeeded: bool
    executor_results: list[dict[str, Any]]
    traces: list[dict[str, Any]]
    logical_messages: list[dict[str, Any]]
    retrieval_audit: dict[str, Any]
    elapsed_seconds: float


class FormalRuntime:
    def __init__(self, group: str, memory: GatedSharedMemoryV2 | None) -> None:
        self.group, self.memory = group, memory
        self.broker = TcpAgentBroker(make_v8r2_openai_backend, timeout=90, provider_endpoint_logical_name="local_llama_server", action_payload_codec="canonical_cbor")
        self.pids: dict[str, int] = {}
        self.sequence = 0

    def start(self) -> None:
        roles = ["Planner", "Solver", "Summarizer"]
        if self.group != "NoRetriever": roles.insert(1, "Retriever")
        if self.group != "NoCritic": roles.insert(-1, "Critic")
        self.pids = {role: self.broker.start_worker(role) for role in roles}

    def call(self, role: str, prompt: str, parent_ids: list[str], state: dict[str, Any], stage: str, task_id: str, logical: list[dict[str, Any]]) -> tuple[str, dict[str, Any], str]:
        began = time.perf_counter()
        response = self.broker.request(role, prompt, parent_message_ids=parent_ids, state=state, next_action=stage)
        elapsed = time.perf_counter() - began
        payload, trace = dict(response["payload"]), dict(response["trace"])
        event = {"task_id": task_id, "role": role, "stage": stage, "message_type": "ACTION", "sequence_id": self.sequence, "logical_payload_sha256": sha(f"{task_id}|{role}|{stage}|{trace['output_hash']}"), "elapsed_seconds": elapsed, "actual_bytes_written": self.broker.route_trace[-1]["sender_bytes"]}
        self.sequence += 1; logical.append(event)
        trace["elapsed_seconds"] = elapsed
        return str(payload["text"]), trace, str(payload["input_tcp_message_id"])

    def run_task(self, task: dict[str, Any]) -> FormalTaskResult:
        started = time.perf_counter(); task_id = task["task_id"]; state = {"task_id": task_id, "phase": "plan"}; parents: list[str] = []; traces: list[dict[str, Any]] = []; logical: list[dict[str, Any]] = []
        plan, trace, msg = self.call("Planner", f"Plan only from this public task: {task['description']} Signature: {task['signature']}", parents, state, "plan", task_id, logical); traces.append(trace); parents.append(msg)
        retrieved: list[dict[str, Any]] = []
        if self.group != "NoRetriever":
            if self.memory is not None:
                retrieved = [asdict(record) for record in self.memory.retrieve(task_id=task_id, topic=task["description"], tags=task["edge_case_tags"], task_type="public_candidate_generation")]
            _, trace, msg = self.call("Retriever", f"Retrieve public constraints for {task['description']}; return no code.", parents, state, "retrieve", task_id, logical); traces.append(trace); parents.append(msg)
        retrieval_audit = {
            "task_id": task_id,
            "retriever_called": self.group != "NoRetriever",
            "memory_enabled": self.memory is not None,
            "retrieval_empty": not retrieved,
            "accepted_memory_ids": [record["memory_id"] for record in retrieved],
            "source_task_ids": [record["source_task_id"] for record in retrieved],
            "self_excluded": task_id not in [record["source_task_id"] for record in retrieved],
            "future_task_blindness_valid": all(record["source_task_id"] != task_id for record in retrieved),
        }
        memory_block = [{"memory_id": record["memory_id"], "summary": record["summary"], "reusable_strategy": record["reusable_strategy"]} for record in retrieved]
        solver_prompt = f"Write Python code only. Public task: {task['description']} Signature: {task['signature']}. Public prior memory: {memory_block}"
        first, trace, msg = self.call("Solver", solver_prompt, parents, state, "solve_attempt_1", task_id, logical); traces.append(trace); parents.append(msg)
        observations = [run_public_executor(first, task)]; final, attempts, repair = first, 1, False
        if not observations[-1]["passed"] and self.group != "NoCritic":
            state = {**state, "phase": "critic", "public_failure_code": observations[-1]["failure_code"]}
            advice, trace, msg = self.call("Critic", f"Give public repair advice for failure {observations[-1]['failure_code']} on signature {task['signature']}; no code.", parents, state, "critic", task_id, logical); traces.append(trace); parents.append(msg)
            final, trace, msg = self.call("Solver", f"Revise Python code for {task['signature']} using Critic advice. Return code only.", parents, state, "solve_attempt_2", task_id, logical); traces.append(trace); parents.append(msg)
            attempts, repair = 2, True; observations.append(run_public_executor(final, task))
        final_passed = observations[-1]["passed"]
        # Summarizer is real in all groups; only Full writes successful reusable memory.
        summary, trace, _ = self.call("Summarizer", f"Give one concise public reusable strategy sentence for completed task {task['description']}; no code, no paths, no tests.", parents, {**state, "phase": "summarize"}, "summarize", task_id, logical); traces.append(trace)
        if self.group == "Full" and self.memory is not None and final_passed:
            clean = sanitize_memory(summary)
            if clean is not None:
                self.memory.write(source_agent="Summarizer", created_at="formal-run", task_topic=task["description"], summary=clean, tags=task["edge_case_tags"], task_type="public_candidate_generation", provenance="real_summarizer_public_only", confidence=0.65, success_status="success", source_task_id=task_id, algorithm_family=task["algorithm_family"], edge_case_tags=task["edge_case_tags"], applicability_conditions=("same public task family", "prior completed task only"), reusable_strategy=clean, source_result="success", summarizer_request_sha256=trace["prompt_hash"], summarizer_response_sha256=trace["output_hash"], sanitization_status="accepted")
        return FormalTaskResult(task_id, final_passed, observations[0]["passed"], attempts, not final_passed, repair, repair and final_passed, observations, traces, logical, retrieval_audit, time.perf_counter()-started)

    def shutdown(self) -> dict[str, Any]:
        return self.broker.shutdown()
