from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Iterable


BLOCKED = {"candidate_code", "raw_response", "private", "official", "hidden_reference_tests", "canonical_solution"}


@dataclass
class MemoryRecord:
    memory_id: str
    source_agent: str
    source_task_id: str
    task_family_id: str
    created_at: str
    task_signature: str
    algorithm_family: str
    edge_case_tags: list[str]
    applicability_conditions: list[str]
    reusable_strategy: str
    constraints: list[str]
    failure_pattern: str
    successful_public_pattern: str
    public_evidence_hash: str
    generated_tests_hash: str
    validation_status: str
    confidence: float
    reuse_count: int = 0
    helpful_count: int = 0
    harmful_count: int = 0
    reward_history: list[float] = field(default_factory=list)
    negative_transfer_history: list[str] = field(default_factory=list)
    version: str = "m11.0"
    ttl: int = 10

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


class EvidenceGatedMemory:
    def __init__(self, confidence_threshold: float = 0.65, top_k: int = 3, token_budget: int = 128) -> None:
        self.confidence_threshold = confidence_threshold
        self.top_k = top_k
        self.token_budget = token_budget
        self.records: list[MemoryRecord] = []

    @staticmethod
    def _assert_public(*values: str) -> None:
        joined = " ".join(values).lower()
        if any(blocked in joined for blocked in BLOCKED):
            raise ValueError("unsafe memory content")

    def write_from_public_experience(self, **kwargs: object) -> MemoryRecord:
        text_values = [str(v) for v in kwargs.values() if isinstance(v, (str, int, float))]
        self._assert_public(*text_values)
        record = MemoryRecord(
            memory_id=str(kwargs.get("memory_id") or f"m11_{len(self.records)+1:04d}"),
            source_agent=str(kwargs["source_agent"]),
            source_task_id=str(kwargs["source_task_id"]),
            task_family_id=str(kwargs["task_family_id"]),
            created_at=str(kwargs.get("created_at") or datetime.now(timezone.utc).isoformat()),
            task_signature=str(kwargs["task_signature"]),
            algorithm_family=str(kwargs["algorithm_family"]),
            edge_case_tags=list(kwargs.get("edge_case_tags", [])),
            applicability_conditions=list(kwargs.get("applicability_conditions", [])),
            reusable_strategy=str(kwargs["reusable_strategy"]),
            constraints=list(kwargs.get("constraints", [])),
            failure_pattern=str(kwargs.get("failure_pattern", "")),
            successful_public_pattern=str(kwargs.get("successful_public_pattern", "")),
            public_evidence_hash=str(kwargs.get("public_evidence_hash") or hashlib.sha256(str(kwargs).encode()).hexdigest()),
            generated_tests_hash=str(kwargs.get("generated_tests_hash") or "unavailable"),
            validation_status=str(kwargs.get("validation_status", "public_validation_success")),
            confidence=float(kwargs.get("confidence", 0.0)),
            ttl=int(kwargs.get("ttl", 10)),
        )
        self.records.append(record)
        return record

    def retrieve(self, *, task_family_id: str, description: str, signature: str, tags: Iterable[str]) -> tuple[list[MemoryRecord], list[str]]:
        query_tags = set(tags)
        query_words = set(re.findall(r"[a-zA-Z0-9_]+", f"{description} {signature}".lower()))
        accepted: list[tuple[float, MemoryRecord]] = []
        rejected: list[str] = []
        for record in self.records:
            if record.validation_status != "public_validation_success":
                rejected.append(f"{record.memory_id}:validation")
                continue
            if record.confidence < self.confidence_threshold:
                rejected.append(f"{record.memory_id}:confidence")
                continue
            if record.task_family_id != task_family_id:
                rejected.append(f"{record.memory_id}:family")
                continue
            if set(record.edge_case_tags) and not (set(record.edge_case_tags) & query_tags):
                rejected.append(f"{record.memory_id}:tags")
                continue
            words = set(re.findall(r"[a-zA-Z0-9_]+", record.reusable_strategy.lower()))
            score = len(words & query_words) / max(1, len(words | query_words)) + 0.2 * len(set(record.edge_case_tags) & query_tags)
            accepted.append((score, record))
        accepted.sort(key=lambda item: item[0], reverse=True)
        return [record for _, record in accepted[: self.top_k]], rejected
