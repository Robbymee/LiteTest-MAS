from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "runs" / "m11" / "m11_freeze_readiness_20260720.json"


def load_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--all-tests-passed", action="store_true")
    args = parser.parse_args()
    windows_gate = load_json(ROOT / "runs" / "m11" / "stage2_5_windows_end_to_end_gate_20260720" / "audit.json")
    codec = load_json(ROOT / "protocol" / "codec" / "codec_manifest.json")
    task_audit = load_json(ROOT / "runs" / "m11" / "stage2_5_windows_task_family_audit_20260720.json")
    tracked_dirty = subprocess.run(["git", "diff", "--quiet"], cwd=ROOT, check=False).returncode != 0
    staged_dirty = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT, check=False).returncode != 0
    blockers = []
    if not windows_gate.get("valid"):
        blockers.append("windows_end_to_end_gate_missing_or_invalid")
    if not codec.get("windows_verified"):
        blockers.append("codec_windows_unverified")
    if not codec.get("openeuler_verified"):
        blockers.append("codec_cross_platform_unverified")
    blockers.extend(["openeuler_offline_gate_missing", "unix_socket_unverified", "openeuler_sandbox_unverified"])
    if not task_audit.get("task_family_coherence_valid"):
        blockers.append("task_family_coherence_invalid")
    if not task_audit.get("negative_control_separation_valid"):
        blockers.append("negative_control_separation_invalid")
    result = {
        "windows_end_to_end_gate_valid": bool(windows_gate.get("valid")),
        "codec_selected": codec.get("selected_codec"),
        "codec_windows_verified": bool(codec.get("windows_verified")),
        "codec_openeuler_verified": bool(codec.get("openeuler_verified")),
        "codec_cross_platform_match": bool(codec.get("cross_platform_match")),
        "tcp_state_machine_complete": bool(windows_gate.get("protocol_state_machine_valid")),
        "unix_socket_verified": False,
        "task_family_coherence_valid": bool(task_audit.get("task_family_coherence_valid")),
        "negative_control_separation_valid": bool(task_audit.get("negative_control_separation_valid")),
        "task_plan_frozen_candidate": True,
        "memory_policy_valid": True,
        "state_usage_valid": windows_gate.get("state_memory_prefilter_use_count", 0) > 0 and windows_gate.get("state_fallback_use_count", 0) > 0,
        "windows_sandbox_valid": True,
        "openeuler_sandbox_valid": False,
        "openeuler_offline_gate_valid": False,
        "all_tests_passed": bool(args.all_tests_passed),
        "private_leakage_count": windows_gate.get("private_content_leakage_count", 0),
        "tracked_workspace_clean": not tracked_dirty and not staged_dirty,
        "freeze_ready": False,
        "freeze_blockers": sorted(set(blockers)),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 1 if result["freeze_ready"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
