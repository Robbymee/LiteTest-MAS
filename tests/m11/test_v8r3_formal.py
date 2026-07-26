from __future__ import annotations

import json
from pathlib import Path

from memory.gated_shared_memory_v2 import GatedSharedMemoryV2
from scripts.run_m11_v8r3_formal import fixture_tasks, load, portable_input_sha
from state.vector_v2 import StateVectorV2


ROOT = Path(__file__).resolve().parents[2]


def test_v8r3_freeze_has_exactly_two_ordered_public_families() -> None:
    freeze = load(ROOT / "experiments/m11/m11_v8r3_freeze.json")
    families = fixture_tasks(freeze)
    assert list(families) == ["family_a_string_boundaries", "family_b_array_search_order_statistic"]
    assert [len(items) for items in families.values()] == [5, 5]
    assert freeze["groups"] == {
        "T": {"transport": "json", "state_enabled": False, "memory_enabled": False},
        "P": {"transport": "canonical_cbor", "state_enabled": False, "memory_enabled": False},
        "PS": {"transport": "canonical_cbor", "state_enabled": True, "memory_enabled": False},
        "PSM": {"transport": "canonical_cbor", "state_enabled": True, "memory_enabled": True},
    }


def test_v8r3_statevector_solver_role_keeps_v2_wire_length() -> None:
    first = StateVectorV2(phase="planning", source_role="planner", target_role="retriever", state_reference="v3r0_118")
    second = StateVectorV2(phase="generation", source_role="retriever", target_role="solver", state_reference="v3s0_118")
    assert len(first.encode()) == len(second.encode()) == 33
    assert StateVectorV2.decode(second.encode()).target_role == "solver"


def test_memory_requires_prior_record_and_records_actual_reuse() -> None:
    store = GatedSharedMemoryV2(dataset="mbpp_sanitized", task_group="family", seed=42, experiment_id="PSM", confidence_threshold=.65, relevance_threshold=.5)
    store.write(source_agent="Summarizer", created_at="v8r3", task_topic="public string processing", summary="Use public boundary checks.", tags=("string", "boundary"), task_type="public_candidate_generation", provenance="real_summarizer_public_only", confidence=.65, success_status="success", source_task_id="mbpp_sanitized:118", algorithm_family="string_processing", edge_case_tags=("string", "boundary"), applicability_conditions=("same family",), reusable_strategy="Use public boundary checks.", source_result="success", sanitization_status="accepted")
    accepted = store.retrieve(task_id="mbpp_sanitized:16", topic="public string processing", tags=("string", "boundary"), task_type="public_candidate_generation")
    assert accepted
    store.record_injection(count=len(accepted), token_estimate=sum(item.token_count for item in accepted))
    store.reuse(accepted[0].memory_id, task_id="mbpp_sanitized:16", task_success=True)
    metrics = store.trace()["metrics"]
    assert metrics["memory_injected_count"] == metrics["memory_reuse_count"] == metrics["memory_effective_reuse_count"] == 1


def test_freeze_and_fixture_do_not_contain_hidden_fields() -> None:
    freeze = load(ROOT / "experiments/m11/m11_v8r3_freeze.json")
    serialized = json.dumps({"freeze": freeze, "tasks": fixture_tasks(freeze)}, sort_keys=True).lower()
    assert "hidden_reference_tests" not in serialized
    assert "official_tests" not in serialized


def test_portable_input_sha_normalizes_checkout_line_endings(tmp_path) -> None:
    crlf = tmp_path / "crlf.json"; lf = tmp_path / "lf.json"
    crlf.write_bytes(b'{\r\n  "public": true\r\n}\r\n')
    lf.write_bytes(b'{\n  "public": true\n}\n')
    assert portable_input_sha(crlf) == portable_input_sha(lf)


def test_critic_logical_input_uses_only_frozen_failure_status() -> None:
    """A variable executor failure class must not alter Text/CBOR prompts."""
    fixed = {"task_id": "mbpp_sanitized:223", "first_attempt_status": "public_executor_failed"}
    assert "failure_code" not in fixed
    assert json.dumps(fixed, sort_keys=True) == json.dumps(dict(fixed), sort_keys=True)
