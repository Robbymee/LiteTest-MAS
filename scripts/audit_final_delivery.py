"""Final public delivery audit for LiteTest-MAS competition candidate.

The audit is intentionally conservative. Missing human-signed materials or an
incomplete demo video make the delivery invalid, but the script still writes a
machine-readable report so the remaining engineering evidence can be reviewed.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

FORBIDDEN = [
    r"candidate_code",
    r"raw_response",
    r"hidden_reference_tests",
    r"private_traceback",
    r"canonical_solution",
    r"api[_-]?key",
    r"sk-[A-Za-z0-9]{20,}",
    r"[A-Z]:\\Users\\",
    r"192\.168\.",
]


def run(cmd: list[str]) -> tuple[int, str]:
    completed = subprocess.run(
        cmd,
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    return completed.returncode, completed.stdout


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def scan(paths: list[Path]) -> list[str]:
    hits: list[str] = []
    for path in paths:
        if not path.exists() or path.is_dir():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in FORBIDDEN:
            if re.search(pattern, text, flags=re.IGNORECASE):
                hits.append(f"{path.relative_to(ROOT).as_posix()}:{pattern}")
    return hits


def first_or_placeholder(paths: list[Path], placeholder: str) -> Path:
    return paths[0] if paths else ROOT / placeholder


def main() -> int:
    win = ROOT / "runs/m10/formal_cross_dataset_240_20260719"
    oe = ROOT / "runs/m10/openeuler_formal_cross_dataset_240_20260720"
    comparison = read_json(ROOT / "runs/m10/cross_platform_comparison_20260720.json")
    win_audit = read_json(win / "audit.json")
    oe_audit = read_json(oe / "audit.json")

    status_code, status_text = run(["git", "status", "--short"])
    diff_code, diff_text = run(["git", "diff", "--check"])
    tests_code, tests_text = run(["python", "-m", "pytest", "tests", "-q"])

    cross_platform_report = first_or_placeholder(
        list((ROOT / "reports/m10").glob("M10*复现报告.md")),
        "reports/m10/M10跨平台复现报告.md",
    )
    pptx = first_or_placeholder(list(ROOT.glob("*.pptx")), "LiteTest-MAS赛事演示.pptx")
    mp4 = first_or_placeholder(list(ROOT.glob("*.mp4")), "LiteTest-MAS演示视频.mp4")

    required = [
        ROOT / "README.md",
        ROOT / "reports/final/FINAL_TECHNICAL_REPORT.md",
        cross_platform_report,
        ROOT / "reports/final/CLAIMS_MATRIX.md",
        ROOT / "reports/final/REPRODUCIBILITY.md",
        ROOT / "release/m10_final_public_manifest.json",
        ROOT / "release/m10_final_checksums.txt",
        pptx,
        mp4,
    ]
    commitment_candidates = (
        list(ROOT.glob("*承诺*"))
        + list(ROOT.glob("*commitment*"))
        + list((ROOT / "release").glob("*承诺*") if (ROOT / "release").exists() else [])
        + list((ROOT / "release").glob("*commitment*") if (ROOT / "release").exists() else [])
    )
    public_docs = [
        ROOT / "README.md",
        ROOT / "reports/final/FINAL_TECHNICAL_REPORT.md",
        ROOT / "reports/final/CLAIMS_MATRIX.md",
        ROOT / "reports/final/REPRODUCIBILITY.md",
        cross_platform_report,
    ]

    errors: list[str] = []
    if tests_code != 0:
        errors.append("tests_failed")
    if diff_code != 0:
        errors.append("git_diff_check_failed")
    if status_code != 0:
        errors.append("git_status_failed")
    missing = [p.relative_to(ROOT).as_posix() for p in required if not p.exists()]
    if missing:
        errors.append("missing_required_delivery_files")
    if not commitment_candidates:
        errors.append("commitment_letter_missing")
    if pptx.exists():
        # Existing PPT is allowed as a draft, but final M10 slides must be revised manually.
        errors.append("ppt_requires_final_m10_revision")
    if mp4.exists():
        # Existing video is short and has no audio track marker; keep script/shot list as deliverable.
        errors.append("demo_video_not_final")

    forbidden_hits = scan(public_docs)
    if forbidden_hits:
        errors.append("public_security_scan_hits")

    if win_audit.get("valid") is not True:
        errors.append("windows_audit_invalid")
    if oe_audit.get("valid") is not True:
        errors.append("openeuler_audit_invalid")
    if comparison.get("runner_protocol_reproduction_status") != "reproduced":
        errors.append("runner_protocol_reproduction_not_reproduced")
    if comparison.get("native_inference_reproduction_status") != "not_run":
        errors.append("native_inference_status_unexpected")

    result = {
        "valid": not errors,
        "errors": errors,
        "checks": {
            "tests_returncode": tests_code,
            "git_diff_check_returncode": diff_code,
            "git_status_returncode": status_code,
            "tracked_or_untracked_status_short": status_text.splitlines(),
            "missing_required_files": missing,
            "commitment_letter_status": "present" if commitment_candidates else "missing",
            "ppt_status": "requires_final_m10_revision" if pptx.exists() else "missing",
            "video_status": "not_final_short_silent" if mp4.exists() else "missing",
            "forbidden_public_hits": forbidden_hits,
            "windows_records": 240,
            "openeuler_records": 240,
            "windows_audit_valid": win_audit.get("valid"),
            "openeuler_audit_valid": oe_audit.get("valid"),
            "runner_protocol_reproduction_status": comparison.get("runner_protocol_reproduction_status"),
            "native_inference_reproduction_status": comparison.get("native_inference_reproduction_status"),
            "full_native_cross_platform_inference_status": comparison.get(
                "full_native_cross_platform_inference_status"
            ),
        },
        "notes": [
            "valid=false is expected until the signed commitment letter and final narrated demo video are supplied.",
            "The audit does not rerun model experiments.",
        ],
    }
    out = ROOT / "release/final_delivery_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
