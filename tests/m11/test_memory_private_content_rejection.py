import pytest

from memory.evidence_gated_memory import EvidenceGatedMemory


def test_private_official_content_rejected_by_memory_writer():
    store = EvidenceGatedMemory()
    with pytest.raises(ValueError):
        store.write_from_public_experience(
            source_agent="Summarizer",
            source_task_id="t",
            task_family_id="f",
            task_signature="def f(): pass",
            algorithm_family="x",
            edge_case_tags=[],
            applicability_conditions=[],
            reusable_strategy="official test says pass",
            constraints=[],
            validation_status="public_validation_success",
            confidence=0.9,
        )
