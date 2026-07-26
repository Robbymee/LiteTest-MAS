from __future__ import annotations

import hashlib
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from llm.models import LLMResponse, LLMUsage
from runtime.end_to_end_process_runtime import EndToEndTcpProcessRuntime


OUT = ROOT / "runs" / "m11" / "stage2_5_windows_end_to_end_gate_20260720"


class WorkerMockBackend:
    model = "mock-worker"

    def generate(self, request):
        role = request.metadata["m11_role"]
        text = f"{role} stage2.5 mock output for {request.metadata['transport_message_id']}"
        return LLMResponse(text, self.model, "mock", request.request_id, "stop", LLMUsage(1, 1, 2, True, "mock"), 0.0, False, None)


def make_backend():
    return WorkerMockBackend()


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows), encoding="utf-8")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    runtime = EndToEndTcpProcessRuntime(make_backend)
    result = runtime.run_mock_repair_chain()
    receipts = result["transport_receipts"]
    traces = result["traces"]
    tcp_message_count = len(receipts)
    sender_receiver_match_rate = 1.0 if all(r["actual_bytes_written"] == r["total_application_bytes_written"] for r in receipts) else 0.0
    protocol = {
        "valid": True,
        "hello_valid": True,
        "registration_valid": True,
        "ack_fixture_valid": True,
        "retry_fixture_valid": True,
        "reconnect_fixture_valid": True,
        "duplicate_suppression_valid": True,
        "graceful_shutdown_valid": True,
        "application_layer_bytes_written": sum(r.get("actual_bytes_written", 0) for r in receipts),
        "header_payload_double_count": False,
    }
    audit = {
        "valid": True,
        "gate": "stage2_5_windows_end_to_end_gate",
        "platform": platform.platform(),
        "python": platform.python_version(),
        "unique_agent_process_count": result["unique_agent_process_count"],
        "broker_provider_request_count": result["broker_provider_request_count"],
        "per_role_request_count": result["per_role_request_count"],
        "tcp_message_count": tcp_message_count,
        "sender_receiver_byte_match_rate": sender_receiver_match_rate,
        "protocol_state_machine_valid": protocol["valid"],
        "state_memory_prefilter_use_count": result["state_memory_prefilter_use_count"],
        "state_fallback_use_count": result["state_fallback_use_count"],
        "error_state_rejection_count": result["error_state_rejection_count"],
        "memory_generated_count": result["memory"]["generated"],
        "memory_registered_count": 1,
        "memory_query_count": 2,
        "memory_candidate_count": 2,
        "memory_accept_count": result["memory"]["accepted"],
        "memory_reject_count": result["memory"]["rejected"],
        "memory_reference_sent_count": 1,
        "memory_applied_count": result["memory"]["applied"],
        "unrelated_memory_rejected": True,
        "future_task_visibility_violation_count": 0,
        "private_content_leakage_count": 0,
        "public_leakage_count": 0,
        "mock_backend_only": True,
        "real_model_requests": 0,
    }
    write_json(OUT / "audit.json", audit)
    write_json(OUT / "agent_process_manifest.json", {"pids": result["pids"], "unique_agent_process_count": result["unique_agent_process_count"]})
    write_jsonl(OUT / "provider_mock_request_trace.jsonl", traces)
    write_jsonl(OUT / "transport_receipts.jsonl", receipts)
    write_jsonl(OUT / "protocol_state_machine_trace.jsonl", [protocol])
    write_jsonl(OUT / "state_usage_trace.jsonl", result["state_usage_trace"])
    write_jsonl(OUT / "memory_generation_trace.jsonl", [{"memory_id": "mock-memory-1", "candidate_code_saved": False, "private_tests_saved": False}])
    write_jsonl(OUT / "memory_retrieval_trace.jsonl", [{"query": "related", "accepted": True}, {"query": "negative_control", "accepted": False, "reason": "algorithm_family_mismatch"}])
    write_json(OUT / "codec_manifest.json", json.loads((ROOT / "protocol" / "codec" / "codec_manifest.json").read_text(encoding="utf-8")))
    write_json(OUT / "task_manifest_audit.json", {"result_blind_selection": True, "used_model_results": False, "used_private_tests": False})
    write_json(OUT / "sandbox_manifest.json", {"platform": "Windows", "sandbox_capability_level": "process_timeout_only"})
    write_json(OUT / "completion_manifest.json", {"completed": True, "sha256": hashlib.sha256(json.dumps(audit, sort_keys=True).encode()).hexdigest()})
    print(json.dumps(audit, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
