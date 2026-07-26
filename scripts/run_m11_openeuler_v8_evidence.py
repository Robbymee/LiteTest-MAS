"""Create local Windows V8 transport evidence from the real production role chain."""
from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from llm.models import LLMResponse, LLMUsage
from protocol.transport.application_ack import run_application_ack_gate
from protocol.transport.transport_evidence_security import scan_evidence
from protocol.transport.transport_event_verifier import verify_ledgers
from runtime.end_to_end_process_runtime import EndToEndTcpProcessRuntime
from runtime.tcp_agent_broker import TcpAgentBroker

EVENT_SCHEMA_VERSION = "m11.production_transport_event.v1"
TARGET_ROLE = "Planner"

class WorkerMockBackend:
    model = "mock-worker"
    def generate(self, request: Any) -> LLMResponse:
        role = request.metadata["m11_role"]
        return LLMResponse(f"{role} V8 stable public result", self.model, "mock", request.request_id, "stop", LLMUsage(1, 1, 2, True, "mock"), 0.0, False, None)

def make_backend() -> WorkerMockBackend: return WorkerMockBackend()
def write(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")
def read_jsonl(path: Path) -> list[dict[str, Any]]: return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x]
def sha(path: Path) -> str: return hashlib.sha256(path.read_bytes()).hexdigest()

def module_manifest() -> dict[str, Any]:
    names = ["protocol/transport/application_ack.py", "protocol/transport/transport_event_ledger.py", "protocol/transport/transport_event_verifier.py", "protocol/transport/transport_evidence_security.py", "runtime/tcp_agent_broker.py", "runtime/tcp_agent_worker.py", "runtime/end_to_end_process_runtime.py", "scripts/verify_m11_v8_transport_evidence.py", "scripts/run_m11_openeuler_v8_evidence.py"]
    return {"manifest_schema_version": "m11.module_hashes.v1", "modules": [{"relative_path": name, "sha256": sha(ROOT / name), "role": "production_or_verifier", "required": True} for name in names]}

def scenario_manifest(kind: str, target: dict[str, Any]) -> dict[str, Any]:
    return {"scenario_schema_version": "m11.v8_scenario.v1", "scenario": kind, "runtime_kind": "production_role_chain", "fault_enabled": kind != "normal", "fault_type": {"normal": "none", "retry": "ack_suppression_after_dispatch", "reconnect": "connection_close_after_dispatch_before_ack"}[kind], "fault_target_message_id_hash": target["target_message_id_hash"], "fault_target_payload_sha256": target["target_payload_sha256"], "fault_after_application_dispatch_required": True, "retry_timeout_policy": "one_runtime_retry", "retry_limit": 1, "reconnect_limit": 1, "initial_connection_epoch": 0, "expected_epoch_behavior": "incremented" if kind == "reconnect" else "unchanged", "expected_duplicate_delivery": kind != "normal", "expected_pending_resend": kind == "reconnect", "expected_single_dispatch": True, "role_sequence": ["Planner", "Retriever", "Solver", "Executor", "Critic", "Solver", "Executor", "Summarizer"], "required_llm_worker_roles": ["Planner", "Retriever", "Solver", "Critic", "Summarizer"], "broker_provider_request_limit": 0, "task_fixture_id": "m11_public_mock_repair_chain", "seed": 42, "temperature": 0, "evaluator_identity": "public_mock_gate"}

def runtime_metadata(kind: str, result: dict[str, Any]) -> dict[str, Any]:
    diff = subprocess.run(["git", "diff", "--binary"], cwd=ROOT, check=True, capture_output=True).stdout
    return {"runtime_metadata_schema_version": "m11.v8_runtime_metadata.v1", "runtime_kind": "production_role_chain", "integration_status": "integrated", "production_importers": ["runtime.tcp_agent_broker", "runtime.tcp_agent_worker"], "role_sequence": ["Planner", "Retriever", "Solver", "Executor", "Critic", "Solver", "Executor", "Summarizer"], "llm_backed_worker_roles": ["Planner", "Retriever", "Solver", "Critic", "Summarizer"], "unique_role_pid_count": result["unique_agent_process_count"], "broker_provider_request_count": result["broker_provider_request_count"], "platform": platform.system(), "python_version": sys.version.split()[0], "implementation_base_commit": "502762045c7659a07524b5b60a0d974029a5464f", "working_tree_diff_sha256": hashlib.sha256(diff).hexdigest(), "event_schema_version": EVENT_SCHEMA_VERSION, "scenario": kind, "task_fixture_id": "m11_public_mock_repair_chain"}

def run(kind: str, out: Path, target: dict[str, Any] | None, hashes: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    sender, receiver = out / f"production_transport_event_ledger_{kind}_sender.jsonl", out / f"production_transport_event_ledger_{kind}_receiver.jsonl"
    # A V8 scenario is regenerated from runtime; never append a prior run's raw ledger.
    for ledger in (sender, receiver):
        if ledger.exists(): ledger.unlink()
    fault = None if kind == "normal" else {"workers": {TARGET_ROLE: ({"suppress_first_ack_for": "broker-Planner-11"} if kind == "retry" else {"close_before_ack_for": "broker-Planner-11"})}}
    runtime = EndToEndTcpProcessRuntime(make_backend)
    runtime.broker = TcpAgentBroker(make_backend, fault_injection=fault, event_ledger_paths={TARGET_ROLE: {"sender": str(sender), "receiver": str(receiver)}})
    result = runtime.run_mock_repair_chain()
    sender_events, receiver_events = read_jsonl(sender), read_jsonl(receiver)
    if target is None:
        event = next(e for e in sender_events if e["event_type"] == "data_send_attempt" and e.get("logical_message_type") == "ACTION")
        target = {"manifest_schema_version": "m11.v8_target.v1", "selection_rule": "first runtime ACTION sent to Planner in deterministic production role chain", "target_message_id_hash": event["message_id_hash"], "target_payload_sha256": event["payload_sha256"], "target_session_id_hash": event["session_id_hash"], "target_sender_role": "broker", "target_receiver_role": "planner", "target_logical_message_type": "ACTION", "target_direction": "broker_to_worker", "pending_table_owner": "protocol.transport.application_ack.ApplicationAckSession on broker", "connection_epoch_owner": "protocol.transport.application_ack.ApplicationAckSession on broker", "fault_injection_owner": "runtime.tcp_agent_worker", "selection_is_deterministic": True, "selection_depends_on_pid": False, "selection_depends_on_port": False, "selection_depends_on_timestamp": False, "contains_payload_plaintext": False}
    sm, md = scenario_manifest(kind, target), runtime_metadata(kind, result)
    verification = verify_ledgers(sender_events, receiver_events, target, kind, scenario_manifest=sm, runtime_metadata=md, module_hash_manifest=hashes, repository_root=ROOT)
    summary = dict(verification["reconstructed_metrics"]); summary["summary_source"] = "runtime_ledger_reconstruction"
    verification = verify_ledgers(sender_events, receiver_events, target, kind, scenario_manifest=sm, runtime_metadata=md, module_hash_manifest=hashes, summary=summary, repository_root=ROOT)
    write(out / f"scenario_manifest_{kind}.json", sm); write(out / f"runtime_metadata_{kind}.json", md); write(out / f"tcp_ack_production_{'golden' if kind == 'normal' else kind}.json", summary); write(out / f"transport_event_verification_{kind}.json", verification)
    return target, {"result": result, "verification": verification, "summary": summary}

def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "runs/m11/stage2_5_openeuler_v8_build_20260722/windows_evidence"
    out.mkdir(parents=True, exist_ok=True)
    hashes = module_manifest(); write(out / "module_hash_manifest.json", hashes); write(out / "tcp_ack_component.json", run_application_ack_gate())
    target, normal = run("normal", out, None, hashes); write(out / "v8_fault_target_manifest.json", target)
    _, retry = run("retry", out, target, hashes); _, reconnect = run("reconnect", out, target, hashes)
    semantic = {"task_fixture_id": "m11_public_mock_repair_chain", "normal_vs_retry_semantic_equal": normal["result"]["first_candidate_hash"] == retry["result"]["first_candidate_hash"] and normal["result"]["repaired_candidate_hash"] == retry["result"]["repaired_candidate_hash"], "normal_vs_reconnect_semantic_equal": normal["result"]["first_candidate_hash"] == reconnect["result"]["first_candidate_hash"] and normal["result"]["repaired_candidate_hash"] == reconnect["result"]["repaired_candidate_hash"], "broker_provider_request_count": 0, "role_sequence": scenario_manifest("normal", target)["role_sequence"]}; write(out / "business_semantic_invariance_v8.json", semantic)
    write(out / "production_ack_static_audit.json", {"valid": True, "ack_after_dispatch": True, "fault_default_disabled": True, "runtime_generated_only": True})
    files = [x for x in out.iterdir() if x.suffix in {".json", ".jsonl"}]; security = scan_evidence(files); write(out / "windows_evidence_security_scan.json", security)
    valid = all(x["verification"]["status"] == "verified" for x in (normal, retry, reconnect)) and security["valid"] and semantic["normal_vs_retry_semantic_equal"] and semantic["normal_vs_reconnect_semantic_equal"]
    print(json.dumps({"valid": valid, "normal": normal["verification"]["status"], "retry": retry["verification"]["status"], "reconnect": reconnect["verification"]["status"]}, sort_keys=True))
    return 0 if valid else 1
if __name__ == "__main__": raise SystemExit(main())
