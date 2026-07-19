import pytest

from memory.evidence_gated_memory import EvidenceGatedMemory


def test_evidence_gate_accepts_related_public_memory_and_rejects_unrelated():
    store = EvidenceGatedMemory(confidence_threshold=0.6)
    store.write_from_public_experience(
        source_agent="Summarizer",
        source_task_id="t1",
        task_family_id="strings",
        task_signature="def f(s: str) -> str",
        algorithm_family="string_processing",
        edge_case_tags=["empty"],
        applicability_conditions=["string input"],
        reusable_strategy="handle empty string and delimiter boundaries",
        constraints=["public only"],
        validation_status="public_validation_success",
        confidence=0.9,
    )
    accepted, rejected = store.retrieve(task_family_id="strings", description="handle empty string", signature="def g(s: str)", tags=["empty"])
    assert len(accepted) == 1
    accepted2, rejected2 = store.retrieve(task_family_id="math", description="prime number", signature="def h(n: int)", tags=["prime"])
    assert accepted2 == []
    assert any("family" in item for item in rejected2)


def test_memory_rejects_private_or_candidate_content():
    store = EvidenceGatedMemory()
    with pytest.raises(ValueError):
        store.write_from_public_experience(
            source_agent="Summarizer",
            source_task_id="t1",
            task_family_id="x",
            task_signature="def f(): pass",
            algorithm_family="x",
            edge_case_tags=[],
            applicability_conditions=[],
            reusable_strategy="contains candidate_code",
            constraints=[],
            validation_status="public_validation_success",
            confidence=0.9,
        )
