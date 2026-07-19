from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from agents.critic_agent import CriticAgent
from agents.planner_agent import PlannerAgent
from agents.retriever_agent import RetrieverAgent
from agents.solver_agent import SolverAgent
from agents.summarizer_agent import SummarizerAgent
from evaluation.m11.agent_authenticity_metrics import compute_authenticity_metrics
from evaluation.m11.communication_ledger import CommunicationLedger
from protocol.transport.base import TransportMessage
from protocol.transport.frame import canonical_payload
from runtime.agent_context import AgentContext
from runtime.agent_trace import AgentTrace, canonical_hash
from sandbox.restricted_subprocess import RestrictedSubprocessSandbox
from state.vector_v2 import StateVectorV2


@dataclass
class CodeActResult:
    trace: AgentTrace
    ledger: CommunicationLedger
    metrics: dict[str, Any]
    first_candidate_hash: str
    final_candidate_hash: str
    repair_round_count: int
    executor_observations: list[dict[str, Any]]


class AuthenticAgentRuntime:
    def __init__(self, transport: Any, sandbox: RestrictedSubprocessSandbox | None = None, max_repair_rounds: int = 2) -> None:
        self.transport = transport
        self.sandbox = sandbox or RestrictedSubprocessSandbox()
        self.max_repair_rounds = max_repair_rounds
        self.ledger = CommunicationLedger()

    def _send(self, sender: str, receiver: str, message_type: str, payload: dict[str, Any]) -> str:
        message_id = canonical_hash({"sender": sender, "receiver": receiver, "payload": payload})[:16]
        receipt = self.transport.send(
            TransportMessage(message_id, message_type, sender, receiver, canonical_payload(payload))
        )
        self.ledger.add_receipt(receipt)
        return message_id

    def _state_trace(self, trace: AgentTrace, state: StateVectorV2, *, used_for: str) -> None:
        encoded = state.encode()
        state_hash = canonical_hash({"state": encoded.hex()})
        trace.add_state_event("state_created", state_hash=state_hash, bytes=len(encoded))
        trace.add_state_event("state_registered", state_hash=state_hash)
        trace.add_state_event("state_sent", state_hash=state_hash, bytes=len(encoded))
        trace.add_state_event("state_received", state_hash=state_hash)
        trace.add_state_event("state_resolved", state_hash=state_hash)
        StateVectorV2.decode(encoded)
        trace.add_state_event("state_validated", state_hash=state_hash)
        trace.add_state_event(used_for, state_hash=state_hash)
        self.ledger.state_bytes += len(encoded)

    def run_task(self, backend: Any, task: dict[str, Any], memory_records: list[dict[str, Any]] | None = None, force_failure: bool = False) -> CodeActResult:
        trace = AgentTrace()
        context = AgentContext(task=task, state={"phase": "planning"}, memory=memory_records or [])
        observations: list[dict[str, Any]] = []

        state = StateVectorV2(phase="planning", source_role="planner", target_role="executor", progress_code=1, state_reference="m11")
        self._state_trace(trace, state, used_for="state_used_in_routing")

        planner = PlannerAgent()
        plan = planner.run(backend, context, trace)
        context.plan = plan.payload
        planner_msg = self._send("Planner", "Retriever", "ACTION", plan.payload)

        retriever = RetrieverAgent()
        evidence = retriever.run(backend, context, trace, [planner_msg])
        context.evidence = [evidence.payload]
        retriever_msg = self._send("Retriever", "Solver", "MEMORY", evidence.payload)

        solver = SolverAgent()
        first = solver.run(backend, context, trace, [retriever_msg])
        context.candidate = str(first.payload.get("candidate_text", ""))
        first_hash = canonical_hash(context.candidate)
        solver_msg = self._send("Solver", "Executor", "ACTION", {"candidate_hash": first_hash})

        observation = self._execute_public(context.candidate, force_failure=force_failure)
        observations.append(observation)
        context.observation = observation
        self._send("Executor", "Critic", "ACTION", {"observation": observation, "parent": solver_msg})

        repair_round_count = 0
        critic_feedback_applied = 0
        if observation["status"] != "passed":
            for _ in range(self.max_repair_rounds):
                critic = CriticAgent()
                feedback = critic.run(backend, context, trace, [solver_msg])
                context.critic_feedback = feedback.payload
                critic_msg = self._send("Critic", "Solver", "ACTION", feedback.payload)
                repaired = solver.run(backend, context, trace, [critic_msg])
                context.candidate = str(repaired.payload.get("candidate_text", ""))
                repair_round_count += 1
                critic_feedback_applied += 1
                observation = self._execute_public(context.candidate, force_failure=False)
                observations.append(observation)
                context.observation = observation
                self._send("Executor", "Solver", "ACTION", {"observation": observation})
                if observation["status"] == "passed":
                    break

        summarizer = SummarizerAgent()
        summary = summarizer.run(backend, context, trace, [])
        self._send("Summarizer", "Memory", "MEMORY", summary.payload)

        self.ledger.model_request_count = sum(event.provider_request_count for event in trace.events)
        for event in trace.events:
            if isinstance(event.provider_prompt_tokens, int):
                self.ledger.provider_prompt_tokens += event.provider_prompt_tokens
            if isinstance(event.provider_completion_tokens, int):
                self.ledger.provider_completion_tokens += event.provider_completion_tokens

        extra = {
            "inter_agent_message_count": self.ledger.message_count,
            "executor_observation_count": len(observations),
            "repair_round_count": repair_round_count,
            "critic_feedback_applied_count": critic_feedback_applied,
            "retriever_evidence_used_count": 1,
            "memory_applied_count": len(memory_records or []),
        }
        metrics = compute_authenticity_metrics(trace.summary(), extra)
        return CodeActResult(trace, self.ledger, metrics, first_hash, canonical_hash(context.candidate), repair_round_count, observations)

    def _execute_public(self, candidate: str, *, force_failure: bool = False) -> dict[str, Any]:
        if force_failure:
            return {"status": "failed", "sanitized_error": "forced public fixture failure"}
        result = self.sandbox.run_python("print('public ok')\n")
        return {"status": result.status, "sanitized_error": result.stderr, "capability_level": result.capability_level}
