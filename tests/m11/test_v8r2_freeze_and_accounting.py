import json
import pytest
from evaluation.m11.communication_ledger import CommunicationLedger, audit_no_double_count
from memory.gated_shared_memory_v2 import GatedSharedMemoryV2
from protocol.transport.receipt import TransportReceipt, utc_now

def test_v8r2_spec_freezes_real_roles_and_public_tasks():
    spec = json.load(open("experiments/m11/m11_v8r2_freeze_spec.json", encoding="utf-8"))
    assert spec["roles_requiring_independent_requests"] == ["Planner", "Solver", "Critic"]
    assert sum(len(values) for values in spec["task_ids"].values()) == 15
    assert spec["memory_policy"]["confidence_threshold"] == 0.65

def test_protocol_total_counts_each_actual_write_once():
    receipt = TransportReceipt("tcp", "c", "m", "ACTION", 1, 10, 20, 30, 5, 7, utc_now(), True, actual_bytes_written=42)
    ledger = CommunicationLedger(); ledger.add_receipt(receipt)
    assert ledger.application_wire_bytes == 42
    assert audit_no_double_count([receipt], 42)


def test_protocol_total_counts_ack_retry_and_reconnect_writes_once_each():
    receipts = [
        TransportReceipt("tcp", "broker-planner", "data", "ACTION", 1, 10, 20, 30, 5, 0, utc_now(), True, actual_bytes_written=30),
        TransportReceipt("tcp", "worker-planner", "ack", "ACK", 1, 10, 5, 15, 15, 0, utc_now(), True, actual_bytes_written=15),
        TransportReceipt("tcp", "broker-planner", "data", "ACTION", 2, 10, 20, 30, 0, 30, utc_now(), True, actual_bytes_written=30),
        TransportReceipt("tcp", "broker-planner-epoch-1", "reconnect", "ACTION", 3, 10, 20, 30, 0, 0, utc_now(), True, actual_bytes_written=30),
    ]
    ledger = CommunicationLedger()
    for receipt in receipts:
        ledger.add_receipt(receipt)
    assert ledger.application_wire_bytes == 105
    assert audit_no_double_count(receipts, 105)


def test_v8r2_memory_required_fields_public_filter_and_future_task_blindness():
    policy = json.load(open("experiments/m11/m11_v8r2_memory_policy.json", encoding="utf-8"))
    store = GatedSharedMemoryV2(dataset="mbpp_sanitized", task_group="v8r2", seed=42, experiment_id="gate", confidence_threshold=policy["confidence_threshold"], relevance_threshold=policy["relevance_threshold"])
    record = store.write(source_agent="Summarizer", created_at="now", task_topic="sort list", summary="use stable public ordering", tags=("list",), task_type="public", provenance="public", confidence=0.8, success_status="success", source_task_id="mbpp_sanitized:1", algorithm_family="sorting", edge_case_tags=("empty",), applicability_conditions=("public interface",), reusable_strategy="validate boundary")
    assert record.schema_version == policy["record_schema_version"]
    assert record.algorithm_family == "sorting"
    assert store.retrieve(task_id="mbpp_sanitized:1", topic="sort list", tags=("list",), task_type="public") == []
    with pytest.raises(ValueError):
        store.write(source_agent="Summarizer", created_at="now", task_topic="x", summary="hidden_reference_tests", tags=(), task_type="public", provenance="public", confidence=0.8, success_status="success", source_task_id="mbpp_sanitized:2")
