from __future__ import annotations

import json
from pathlib import Path

from memory.gated_shared_memory_v2 import GatedSharedMemoryV2
from runtime.v8r2_windows_formal_runtime import run_public_executor, sanitize_memory
from scripts.run_m11_v8r2_windows_formal import GROUPS, replay, task_fixture


def test_public_fixture_is_exactly_the_frozen_order_and_has_no_hidden_fields() -> None:
    tasks = task_fixture()
    assert len(tasks) == 15
    forbidden = {"hidden_reference_tests", "official_tests", "reference_solution", "candidate_code", "raw_response"}
    assert all(not (set(task) & forbidden) for task in tasks)


def test_public_executor_uses_semantic_assertions_deterministically() -> None:
    task = next(item for item in task_fixture() if item["task_id"].endswith(":118"))
    source = "def string_to_list(string):\n    return string.split(' ')\n"
    first, second = run_public_executor(source, task), run_public_executor(source, task)
    assert first == second
    assert first["test_source"] == "public"
    assert first["passed"] is True


def test_summarizer_sanitizer_rejects_code_private_material_and_paths() -> None:
    assert sanitize_memory("Use boundary cases for the public interface.")
    for unsafe in ("def x(): pass", "hidden test", "C:\\private", "/home/user", "Traceback"):
        assert sanitize_memory(unsafe) is None


def test_memory_blocks_self_scope_and_future_references() -> None:
    memory = GatedSharedMemoryV2(dataset="d", task_group="g", seed=42, experiment_id="e")
    memory.write(source_agent="Summarizer", created_at="t", task_topic="public string task", summary="Use public boundary cases.", tags=("string",), task_type="public", provenance="public", confidence=.8, success_status="success", source_task_id="later", algorithm_family="string", edge_case_tags=("string",), applicability_conditions=("prior",), reusable_strategy="Use public boundary cases.", source_result="success", sanitization_status="accepted")
    assert memory.retrieve(task_id="later", topic="public string task", tags=("string",), task_type="public") == []
    assert memory.retrieve(task_id="earlier", topic="public string task", tags=("string",), task_type="public")


def test_same_logical_messages_replay_with_parity_and_no_double_count() -> None:
    logical = [{"task_id": "mbpp_sanitized:118", "role": "Planner", "stage": "plan", "message_type": "ACTION", "sequence_id": 0, "logical_payload_sha256": "a" * 64}]
    text, protocol = replay(logical, "text"), replay(logical, "protocol")
    assert text["logical_payload_hashes"] == protocol["logical_payload_hashes"]
    for result in (text, protocol):
        assert result["sender_receiver_equal"]
        assert result["actual_bytes_written"] == sum(item["actual_bytes_written"] for item in result["receipts"])
        assert result["receipt_count"] == 2


def test_formal_group_set_is_frozen() -> None:
    assert GROUPS == ("Full", "NoCritic", "NoRetriever", "NoMemory")
