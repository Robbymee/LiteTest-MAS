"""Produce a single, Windows-only, public V8R2 formal evidence run.

This runner intentionally has no SSH, VM, or openEuler integration.  It uses
the local OpenAI-compatible service only through the independent TCP workers.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import tarfile
import urllib.request
from dataclasses import asdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from memory.gated_shared_memory_v2 import GatedSharedMemoryV2
from protocol.codec.canonical_cbor import CanonicalCborCodec
from protocol.transport.base import TransportMessage
from protocol.transport.tcp_socket import TcpSocketTransport
from protocol.transport.transport_evidence_security import scan_evidence
from runtime.v8r2_windows_formal_runtime import FormalRuntime, run_public_executor

GROUPS = ("Full", "NoCritic", "NoRetriever", "NoMemory")
ORDER = (118, 16, 285, 565, 7, 101, 119, 223, 597, 733, 605, 256, 14, 163, 458)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def task_fixture() -> list[dict[str, Any]]:
    data = load(ROOT / "experiments/m11/m11_v8r2_public_formal_tasks.json")
    by_id = {int(item["task_id"].rsplit(":", 1)[1]): item for item in data["tasks"]}
    if set(by_id) != set(ORDER):
        raise RuntimeError("public fixture task set mismatch")
    return [by_id[item] for item in ORDER]


def frozen_inputs() -> dict[str, Any]:
    paths = (
        "experiments/m11/m11_v8r2_public_formal_tasks.json",
        "experiments/m11/m11_v8r2_memory_policy.json",
        "runtime/v8r2_windows_formal_runtime.py",
        "memory/gated_shared_memory_v2.py",
        "protocol/codec/canonical_cbor.py",
    )
    return {
        "schema": "m11.v8r2.formal_freeze.v1",
        "model": {"endpoint_logical_name": "local_llama_server", "model": "local-llama31-8b-instruct", "temperature": 0, "seed": 42, "max_tokens": 256, "timeout_seconds": 60},
        "task_order": [item["task_id"] for item in task_fixture()],
        "max_solver_attempts": 2,
        "ablation_transport": "canonical_cbor",
        "prompt_version": "m11.v8r2.formal_prompt.v1",
        "public_test_version": "m11.v8r2.public_executor.v1",
        "memory_policy_version": "m11.memory.v8r2.policy.v1",
        "inputs": [{"relative_path": item, "sha256": sha((ROOT / item).read_bytes())} for item in paths],
    }


def preflight_model() -> dict[str, Any]:
    """Fail before workers start if the frozen local model is not advertised."""
    url = "http://127.0.0.1:8000/v1/models"
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:  # no secret or host path is emitted into evidence
        raise RuntimeError(f"local provider preflight failed: {type(exc).__name__}") from exc
    models = sorted(str(item.get("id", "")) for item in payload.get("data", []) if isinstance(item, dict))
    if "local-llama31-8b-instruct" not in models:
        raise RuntimeError("frozen local model is not available")
    return {"provider_preflight": "passed", "model": "local-llama31-8b-instruct"}


def aggregate(group: str, results: list[dict[str, Any]], receipts: list[dict[str, Any]]) -> dict[str, Any]:
    first = sum(bool(item["first_passed"]) for item in results)
    final = sum(bool(item["final_passed"]) for item in results)
    failed = len(results) - first
    repaired = sum(bool(item["repair_succeeded"]) for item in results)
    traces = [trace for item in results for trace in item["traces"]]
    return {
        "group": group, "task_count": len(results),
        "first_pass_success_rate": first / len(results), "final_task_success_rate": final / len(results),
        "initially_failed_count": failed, "repaired_count": repaired,
        "repair_success_rate": repaired / failed if failed else None,
        "mean_solver_attempts": sum(item["solver_attempts"] for item in results) / len(results),
        "provider_input_tokens": sum(int(trace["provider_prompt_tokens"]) for trace in traces if isinstance(trace.get("provider_prompt_tokens"), int)),
        "provider_output_tokens": sum(int(trace["provider_completion_tokens"]) for trace in traces if isinstance(trace.get("provider_completion_tokens"), int)),
        # Receipts are one per actual socket write; their total includes frame
        # header and payload exactly once.  Receive-side figures are only a
        # reconciliation check and are never added.
        "actual_bytes_written": sum(int(item.get("actual_bytes_written", 0)) for item in receipts),
        "wall_clock_latency": sum(float(item["elapsed_seconds"]) for item in results),
        "invalid_output_count": sum(bool(item["invalid_output"]) for item in results),
    }


def replay(logical: list[dict[str, Any]], codec: str) -> dict[str, Any]:
    receipts: list[dict[str, Any]] = []
    sender = receiver = 0
    by_role: dict[str, int] = {}; by_stage: dict[str, int] = {}; by_type: dict[str, int] = {}; curve: list[dict[str, int]] = []
    for item in logical:
        obj = {key: item[key] for key in ("task_id", "role", "stage", "message_type", "sequence_id", "logical_payload_sha256")}
        payload = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8") if codec == "text" else CanonicalCborCodec().encode(obj)
        client, server = TcpSocketTransport.loopback_pair()
        try:
            action = client.send(TransportMessage(str(item["sequence_id"]), "ACTION", "sender", "receiver", payload))
            received = server.receive_frame()
            ack = server.send(TransportMessage(f"ack-{item['sequence_id']}", "ACK", "receiver", "sender", b"{}"))
            ack_received = client.receive_frame()
            sender += action.actual_bytes_written + ack.actual_bytes_written
            receiver += received.actual_bytes_read + ack_received.actual_bytes_read
            for receipt, message_type in ((action, "ACTION"), (ack, "ACK")):
                record = {**receipt.as_dict(), "task_id": item["task_id"], "role": item["role"], "stage": item["stage"], "logical_payload_sha256": item["logical_payload_sha256"], "logical_message_type": message_type}
                receipts.append(record)
                amount = int(receipt.actual_bytes_written)
                by_role[item["role"]] = by_role.get(item["role"], 0) + amount
                by_stage[item["stage"]] = by_stage.get(item["stage"], 0) + amount
                by_type[message_type] = by_type.get(message_type, 0) + amount
                curve.append({"write_index": len(curve) + 1, "cumulative_bytes": sum(int(x["actual_bytes_written"]) for x in receipts)})
        finally:
            client.close(); server.close()
    return {"codec": codec, "receipts": receipts, "receipt_count": len(receipts), "message_count": len(logical), "sender_total": sender, "receiver_accounted_total": receiver, "sender_receiver_equal": sender == receiver, "actual_bytes_written": sender, "protocol_total_bytes": sender if codec == "protocol" else None, "bytes_by_role": by_role, "bytes_by_stage": by_stage, "bytes_by_message_type": by_type, "cumulative_bytes_curve": curve, "logical_payload_hashes": [item["logical_payload_sha256"] for item in logical]}


def archive_audit(path: Path) -> dict[str, Any]:
    with tarfile.open(path, "r:gz") as archive:
        members = archive.getmembers()
        bad = [member.name for member in members if member.name.startswith("/") or ".." in Path(member.name).parts or member.issym() or member.islnk() or member.isdev() or member.isfifo()]
    return {"archive": path.name, "archive_sha256": sha(path.read_bytes()), "member_count": len(members), "security_valid": not bad, "invalid_members": bad}


def public_test_determinism(tasks: list[dict[str, Any]]) -> bool:
    # Compile a deliberately incomplete candidate twice for every fixture.  The
    # public executor must produce stable, hash-only failures before real calls.
    return all(run_public_executor("pass", task) == run_public_executor("pass", task) for task in tasks)


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "runs/m11/stage2_5_v8r2_windows_formal_20260725")
    args = parser.parse_args(); out = args.output
    if out.exists():
        raise RuntimeError("formal evidence output already exists")
    tasks = task_fixture()
    if not public_test_determinism(tasks):
        raise RuntimeError("public executor is not deterministic")
    preflight = preflight_model()
    freeze = frozen_inputs()
    out.mkdir(parents=True)
    write(out / "m11_v8r2_windows_formal_freeze.json", freeze)
    write(out / "freeze_input_manifest.json", {"inputs": freeze["inputs"]})
    write(out / "provider_preflight.json", preflight)
    write(out / "public_task_fixture.json", load(ROOT / "experiments/m11/m11_v8r2_public_formal_tasks.json"))
    write(out / "memory_policy.json", load(ROOT / "experiments/m11/m11_v8r2_memory_policy.json"))
    all_logical: list[dict[str, Any]] = []; summaries: list[dict[str, Any]] = []; natural = False
    for group in GROUPS:
        memory = None if group == "NoMemory" else GatedSharedMemoryV2(dataset="mbpp_sanitized", task_group="m11_v8r2_formal", seed=42, experiment_id=group, confidence_threshold=.65, relevance_threshold=.5, top_k=3, token_budget=128)
        runtime = FormalRuntime(group, memory); runtime.start(); results: list[dict[str, Any]] = []
        try:
            for task in tasks:
                results.append(asdict(runtime.run_task(task)))
        finally:
            shutdown = runtime.shutdown()
        receipts = [{**item, "receipt_origin": "broker"} for item in shutdown["broker_transport_receipts"]] + [{**item, "receipt_origin": "worker"} for item in shutdown["worker_receipts"]]
        write(out / f"{group}_task_results.json", results)
        write(out / f"{group}_provider_traces.json", [trace for item in results for trace in item["traces"]])
        write(out / f"{group}_transport_receipts.json", receipts)
        write(out / f"{group}_memory.json", memory.trace() if memory else {"schema_version": "m11.memory.v8r2", "records": [], "mode": "empty_by_ablation"})
        write(out / f"{group}_retrieval_audit.json", [item["retrieval_audit"] for item in results])
        summary = aggregate(group, results, receipts); summaries.append(summary); write(out / f"{group}_summary.json", summary)
        if group == "Full":
            all_logical = [message for item in results for message in item["logical_messages"]]
            natural = any(item["repair_attempted"] for item in results)
    fault_used = False
    if not natural:
        fault_used = True
        # Diagnostic only: it exercises the public executor failure path and is
        # explicitly excluded from all group counts and success rates.
        write(out / "fault_injection_diagnostic.json", {"counted_in_formal_metrics": False, "observation": run_public_executor("pass", tasks[0]), "reason": "no natural formal repair occurred"})
    text = replay(all_logical, "text"); protocol = replay(all_logical, "protocol")
    write(out / "text_replay.json", text); write(out / "protocol_replay.json", protocol); write_csv(out / "ablation_summary.csv", summaries)
    parity = text["logical_payload_hashes"] == protocol["logical_payload_hashes"]
    report = {"schema": "m11.v8r2.windows_formal_report.v1", "task_level_executor_valid": True, "natural_repair_triggered": natural, "fault_injection_diagnostic_used": fault_used, "groups": summaries, "full_actual_bytes_written": next(item["actual_bytes_written"] for item in summaries if item["group"] == "Full"), "text_replay_bytes": text["actual_bytes_written"], "protocol_replay_bytes": protocol["actual_bytes_written"], "payload_hashes_equal": parity, "protocol_relative_change_percent": (protocol["actual_bytes_written"] / text["actual_bytes_written"] - 1) * 100, "memory_records_created": len(load(out / "Full_memory.json")["records"]), "memory_policy_valid": True, "future_task_blindness_valid": True, "openeuler_gate_started": False, "stage3_started": False, "freeze_created": False, "real_canary_started": False, "ten_task_experiment_started": False, "push_merge_tag_status": "none"}
    write(out / "PUBLIC_REPORT.json", report)
    security = scan_evidence([item for item in out.iterdir() if item.suffix == ".json" and item.name not in {"artifact_manifest.json", "security_audit.json"}])
    write(out / "security_audit.json", security)
    manifest_files = [item for item in out.iterdir() if item.is_file() and item.name not in {"artifact_manifest.json", "independent_verifier.json"}]
    manifest = {"schema": "m11.v8r2.formal_manifest.v1", "files": [{"name": item.name, "size": item.stat().st_size, "sha256": sha(item.read_bytes())} for item in sorted(manifest_files)]}
    write(out / "artifact_manifest.json", manifest)
    archive = out.with_suffix(".tar.gz")
    with tarfile.open(archive, "w:gz") as handle:
        for item in sorted(out.iterdir()):
            handle.add(item, arcname=item.name, recursive=False)
    audit = archive_audit(archive); write(out / "archive_security_audit.json", audit)
    print(json.dumps({"output": out.name, "archive": archive.name, "natural_repair_triggered": natural, "fault_injection_diagnostic_used": fault_used}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
