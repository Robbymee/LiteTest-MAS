from __future__ import annotations

from pathlib import Path

import pytest

from experiments.m10_runner import GROUPS, LlamaTokenCounter, load_sequences, run_sequence
from protocol.binary_frame import BinaryActionFrame, frame_from_ids
from protocol.compact_v3 import CompactProtocolV3
from protocol.session_registry import SessionRegistry
from runtime.prompt_compiler import compile_executor_prompt, compile_safe_executor_prompt, prompt_semantic_coverage, semantic_hash
from state.delta_vector_v3 import DeltaStateCodec


def public_semantic():
    return {
        "task": {"task_id": "public:1", "function_name": "solve", "description": "public task"},
        "state": {"phase": "generation", "progress_code": 1, "retry_count": 0, "error_code": "none"},
        "memory": [{"summary": "public boundary", "provenance": "public"}],
    }


def test_binary_frame_roundtrip_and_exact_size():
    frame = frame_from_ids(sender_id=1, receiver_id=2, capability_id=3, task_ref=4, state_ref=5, memory_refs=(6, 7), flags=1)
    encoded = frame.encode()
    assert BinaryActionFrame.decode(encoded) == frame
    assert len(encoded) == 16 + 2 * len(frame.memory_refs)
    with pytest.raises(ValueError):
        BinaryActionFrame.decode(encoded[:-1])


def test_session_short_ids_receiver_cache_and_scope_rejection():
    registry = SessionRegistry(scope=("mbpp", "g1", 42, "m10"))
    first, novel = registry.register("task", {"task_id": "public:1"}, receiver="executor")
    repeated, repeated_novel = registry.register("task", {"task_id": "public:1"}, receiver="executor")
    assert novel is True and repeated_novel is False
    assert first.short_id == repeated.short_id == 1
    assert len(first.audit_id) > 32
    assert registry.resolve(first.short_id, receiver="executor") == {"task_id": "public:1"}
    with pytest.raises(ValueError, match="cross-scope"):
        registry.resolve(first.short_id, receiver="summarizer")


def test_state_full_delta_unchanged_and_fallback():
    codec = DeltaStateCodec()
    state = {"phase": "generation", "progress_code": 1, "retry_count": 0, "error_code": "none"}
    full = codec.encode(state)
    assert full is not None and full.is_full
    assert codec.decode(full.payload) == state
    assert codec.encode(state) is None
    changed = {**state, "progress_code": 2}
    delta = codec.encode(changed)
    assert delta is not None and not delta.is_full
    assert codec.decode(delta.payload) == changed
    full_fallback = codec.encode(changed, force_full=True)
    assert full_fallback is not None and full_fallback.is_full

    receiver_without_base = DeltaStateCodec()
    with pytest.raises(ValueError, match="fallback"):
        receiver_without_base.decode(delta.payload)
    assert receiver_without_base.fallback_count == 1


def test_v3_handshake_once_semantic_roundtrip_and_novelty_gate():
    protocol = CompactProtocolV3(scope=("mbpp", "g1", 42, "m10"))
    handshake = protocol.begin_sequence()
    assert protocol.handshake_count == 1 and protocol.handshake_bytes == len(handshake)
    with pytest.raises(ValueError, match="already sent"):
        protocol.begin_sequence()
    semantic = public_semantic()
    first = protocol.transmit(receiver="executor", task=semantic["task"], state=semantic["state"], memory=semantic["memory"], novelty_gate=True)
    restored = protocol.resolve(first, receiver="executor")
    assert semantic_hash(restored) == semantic_hash(semantic) == first.semantic_hash
    second = protocol.transmit(receiver="executor", task=semantic["task"], state=semantic["state"], memory=semantic["memory"], novelty_gate=True)
    assert second.control == ()
    assert second.state_packet is None
    assert protocol.resolve(second, receiver="executor") == semantic


def test_prompt_compiler_excludes_control_plane_and_private_content():
    prompt = compile_executor_prompt(public_semantic())
    assert "handshake" not in prompt
    assert "capability" not in prompt
    assert "compact_protocol" not in prompt
    with pytest.raises(ValueError, match="unsafe"):
        compile_executor_prompt({**public_semantic(), "raw_response": "blocked"})
    with pytest.raises(ValueError, match="unsafe"):
        compile_executor_prompt({**public_semantic(), "task": {"task_id": "private tests"}})


def test_safe_prompt_compiler_preserves_task_and_controls_memory():
    semantic = public_semantic()
    semantic["task"]["signature"] = "solve(x)"
    semantic["task"]["description"] = "Return true when x is not negative and less than 10."
    prompt, audit = compile_safe_executor_prompt(semantic)
    assert "solve(x)" in prompt
    assert semantic["task"]["description"] in prompt
    assert audit["prompt_semantic_coverage_rate"] == 1.0
    assert "handshake" not in prompt and "registry" not in prompt

    conflict = {**semantic, "memory": [{"summary": "not solve should be used"}]}
    prompt, audit = compile_safe_executor_prompt(conflict)
    assert "not solve should be used" not in prompt
    assert audit["memory_conflict_detected"] is True
    assert semantic["task"]["description"] in prompt

    large = {**semantic, "memory": [{"summary": "x " * 300}]}
    prompt, audit = compile_safe_executor_prompt(large, memory_token_budget=10)
    assert "x " * 20 not in prompt
    assert semantic["task"]["description"] in prompt


def test_all_groups_share_semantics_and_metrics_match_actual_bytes():
    tasks = load_sequences(Path(__file__).resolve().parents[1])["mbpp"][:2]
    tokenizer = LlamaTokenCounter()
    for group in GROUPS:
        records = run_sequence(tasks, group=group, seed=42, experiment_id="m10-test", backend_name="mock", max_tokens=32, token_counter=tokenizer)
        assert len(records) == 2
        assert all(record["semantic_hash_match"] for record in records)
        assert all(record["binary_wire_bytes"] == record["control_plane_bytes"] + record["data_plane_bytes"] for record in records)
        assert sum(record["handshake_count"] for record in records) == (0 if group == "C1" else 1)
        assert all(record["task_success"] == "unavailable" for record in records)
        assert all(record["provider_prompt_tokens"] == "unavailable" for record in records)
        if group == "C4":
            assert records[0]["memory_injected_bytes"] > 0
            assert records[1]["memory_injected_bytes"] > 0
