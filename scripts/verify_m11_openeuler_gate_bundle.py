from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tarfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "release/private/m11_openeuler_gate_bundle_v7_20260722.tar.gz"
TOP = "m11_openeuler_gate_bundle_v7"
VERIFY_TMP = ROOT / "release/private/m11_v7_verify_tmp"
ALLOWED_GIT_PREFIXES = (
    "source/.git",
    "source/.git/HEAD",
    "source/.git/config",
    "source/.git/index",
    "source/.git/shallow",
    "source/.git/m11_portable_git_context_manifest.json",
    "source/.git/refs/",
    "source/.git/objects/",
    "source/.git/info/exclude",
)
FORBIDDEN_TEXT = (
    "BEGIN OPENSSH PRIVATE KEY",
    "BEGIN RSA PRIVATE KEY",
    "-----BEGIN PRIVATE KEY-----",
)


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=cwd, text=True, encoding="utf-8", errors="replace", capture_output=True, check=False)


def remove_tree(path: Path) -> None:
    def onerror(func, target, exc_info):
        os.chmod(target, 0o700)
        func(target)

    shutil.rmtree(path, onerror=onerror)


def check_no_unsafe_tar(errors: list[str]) -> list[str]:
    with tarfile.open(ARCHIVE, "r:gz") as tf:
        names = tf.getnames()
        top = {n.split("/", 1)[0] for n in names if n}
        if top != {TOP}:
            errors.append(f"top_level={sorted(top)}")
        git_dirs = [n for n in names if n.endswith("/.git") or "/.git/" in n]
        for name in git_dirs:
            rel = name.split("/", 1)[1] if "/" in name else name
            if not (rel == "source/.git" or any(rel.startswith(prefix) for prefix in ALLOWED_GIT_PREFIXES)):
                errors.append(f"unexpected_git_member:{rel}")
        for m in tf.getmembers():
            if m.name.startswith("/") or ".." in Path(m.name).parts or m.issym() or m.islnk() or m.ischr() or m.isblk() or m.isfifo():
                errors.append(f"unsafe:{m.name}")
            if "win_amd64" in m.name or "win32" in m.name or "macosx" in m.name:
                errors.append(f"non_linux_wheel:{m.name}")
    return names


def audit_git_context(bundle: Path, errors: list[str]) -> dict[str, object]:
    source = bundle / "source"
    git_dir = source / ".git"
    manifest_path = git_dir / "m11_portable_git_context_manifest.json"
    if not manifest_path.exists():
        errors.append("missing:portable_git_context_manifest")
        return {}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    config = (git_dir / "config").read_text(encoding="utf-8")
    lowered = config.lower()
    for token in ["remote.", "credential.", "include.", "includeif.", "extraheader", "sshcommand", "proxy", "user.name", "user.email"]:
        if token in lowered:
            errors.append(f"forbidden_git_config:{token}")
    for rel in ["logs", "hooks", "remotes", "modules", "objects/info/alternates"]:
        if (git_dir / rel).exists():
            errors.append(f"forbidden_git_path:{rel}")
    head = run(["git", "rev-parse", "HEAD"], source)
    tree = run(["git", "rev-parse", "HEAD^{tree}"], source)
    status = run(["git", "status", "--porcelain"], source)
    files = run(["git", "ls-files"], source)
    if head.stdout.strip() != manifest.get("head"):
        errors.append("git_head_mismatch")
    if tree.stdout.strip() != manifest.get("tree"):
        errors.append("git_tree_mismatch")
    if status.stdout.strip():
        errors.append("git_status_not_clean")
    tracked = [line for line in files.stdout.splitlines() if line.strip()]
    if len(tracked) != manifest.get("tracked_file_count"):
        errors.append("tracked_file_count_mismatch")
    for name, rev in manifest.get("protected_revisions", {}).items():
        proc = run(["git", "rev-parse", "--verify", f"{rev}^{{commit}}"], source)
        if proc.returncode != 0:
            errors.append(f"protected_revision_unresolvable:{name}")
        anc = run(["git", "merge-base", "--is-ancestor", rev, "HEAD"], source)
        if anc.returncode != 0:
            errors.append(f"ancestor_mismatch:{name}")
    for name, tag in manifest.get("protected_tags", {}).items():
        proc = run(["git", "rev-parse", "--verify", f"{tag}^{{commit}}"], source)
        if proc.returncode != 0:
            errors.append(f"protected_tag_unresolvable:{name}")
    fsck = run(["git", "fsck", "--connectivity-only", "HEAD^{tree}"], source)
    if fsck.returncode != 0:
        errors.append("git_fsck_connectivity_failed")
    obj = run(["git", "ls-tree", "-r", "-t", "HEAD"], source)
    object_lines = [line for line in obj.stdout.splitlines() if line.strip()]
    forbidden_paths = [line for line in object_lines if any(token in line.lower() for token in ["hidden_reference_tests", "official_hidden_tests", ".ssh/", "id_rsa", "id_ed25519", "candidate_code.json", "raw_response.json"])]
    if forbidden_paths:
        errors.append("forbidden_git_object_path")
    return {"manifest": manifest, "reachable_object_count": len(object_lines), "forbidden_object_paths": forbidden_paths[:10]}


def main() -> int:
    errors: list[str] = []
    if not ARCHIVE.exists():
        errors.append(f"missing_archive:{ARCHIVE}")
    else:
        check_no_unsafe_tar(errors)
    if VERIFY_TMP.exists():
        resolved = VERIFY_TMP.resolve()
        allowed = (ROOT / "release/private").resolve()
        if allowed not in resolved.parents:
            raise RuntimeError(f"refusing to remove verify dir: {resolved}")
        remove_tree(VERIFY_TMP)
    if ARCHIVE.exists():
        with tarfile.open(ARCHIVE, "r:gz") as tf:
            tf.extractall(VERIFY_TMP)
    bundle = VERIFY_TMP / TOP
    required = [
        "run_openeuler_gate.sh",
        "MANIFEST.json",
        "CHECKSUMS.sha256",
        "SOURCE_COMMIT",
        "SOURCE_TREE",
        "source",
        "source/.git",
        "source_tracked_files.txt",
        "source_checksums.sha256",
        "wheels",
        "requirements/m11-openeuler-lock.txt",
        "source_extra_files.json",
    ]
    for rel in required:
        if not (bundle / rel).exists():
            errors.append(f"missing:{rel}")
    git_audit: dict[str, object] = {}
    if bundle.exists():
        for line in (bundle / "CHECKSUMS.sha256").read_text(encoding="utf-8").splitlines():
            expected, rel = line.split("  ", 1)
            if sha(bundle / rel) != expected:
                errors.append(f"checksum:{rel}")
        text = (bundle / "run_openeuler_gate.sh").read_text(encoding="utf-8")
        if "\npython " in text or "\npip " in text:
            errors.append("bare_python_or_pip")
        if "m11_openeuler_gate_results_v7_20260722.tar.gz" not in text:
            errors.append("wrong_result_name")
        if not (bundle / "source/tests/m11").is_dir():
            errors.append("missing:source/tests/m11")
        for rel in [
            "source/datasets/processed/mbpp/mbpp_tasks.jsonl",
            "source/datasets/processed/humaneval_plus/humaneval_plus_tasks.jsonl",
            "source/scripts/run_m11_openeuler_v7_evidence.py",
            "source/scripts/materialize_m11_processed_test_dataset.py",
            "source/scripts/verify_m11_processed_test_dataset.py",
            "source/datasets/manifests/processed_test_dataset_v7.json",
            "negative_inputs/v5_tcp.json",
        ]:
            if not (bundle / rel).exists():
                errors.append(f"missing:{rel}")
        git_audit = audit_git_context(bundle, errors)
        for path in bundle.rglob("*"):
            rel = path.relative_to(bundle).as_posix()
            if rel == "source/scripts/verify_m11_openeuler_gate_bundle.py":
                continue
            if path.is_file() and path.stat().st_size < 1024 * 1024 and ".git/objects" not in path.as_posix():
                content = path.read_text(encoding="utf-8", errors="ignore")
                if any(token.lower() in content.lower() for token in FORBIDDEN_TEXT):
                    errors.append(f"forbidden_text:{rel}")
    result = {"valid": not errors, "errors": errors, "archive": str(ARCHIVE), "archive_sha256": sha(ARCHIVE) if ARCHIVE.exists() else None, "git_audit": git_audit}
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
