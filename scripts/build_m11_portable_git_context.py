from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BRANCH = "experiment/m11-openeuler-v6-ack-evidence"
PROTECTED_REVISIONS = {
    "m9_freeze": "cc7aac0417afb6acab47baaf7449459692fa9444",
    "m9_1_freeze": "c79fd4826627bf61faf5d90540a014d243a59edd",
    "m10_freeze": "87258a0841bce3eb10e0feea71412ac37d91710d",
    "m10_rc": "68f86a5e00edb24a39c0b6203d6184be91a8813a",
    "m11_v3": "1015de5d522c172d067308e2ecbbbb7e681504f7",
    "m11_v4": "0c2c00cd57347a39e3b618f2281174bd03bd988a",
}
PROTECTED_TAGS = {"release_tag": "v1.0.0-experiment"}
EXTRA_EXCLUDES = (
    "/datasets/processed/mbpp/mbpp_tasks.jsonl",
    "/datasets/processed/mbpp/import_errors.json",
    "/datasets/processed/mbpp/import_summary.json",
    "/datasets/processed/humaneval_plus/humaneval_plus_tasks.jsonl",
    "/datasets/processed/humaneval_plus/import_errors.json",
    "/datasets/processed/humaneval_plus/metadata.json",
)
FORBIDDEN_CONFIG_KEYS = (
    "remote.",
    "credential.",
    "include.",
    "includeif.",
    "http.extraheader",
    "core.sshcommand",
    "sshcommand",
    "proxy",
    "user.name",
    "user.email",
)


def run(args: list[str], cwd: Path, *, text: bool = True, input_bytes: bytes | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=cwd, text=text, encoding="utf-8" if text else None, errors="replace" if text else None, input=input_bytes, capture_output=True, check=False)


def check(args: list[str], cwd: Path, *, text: bool = True, input_bytes: bytes | None = None) -> str | bytes:
    proc = run(args, cwd, text=text, input_bytes=input_bytes)
    if proc.returncode != 0:
        raise RuntimeError(f"command failed: {args!r}\nstdout={proc.stdout}\nstderr={proc.stderr}")
    return proc.stdout


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_rmtree(path: Path) -> None:
    if path.exists():
        resolved = path.resolve()
        temp = Path(tempfile.gettempdir()).resolve()
        if temp not in resolved.parents and resolved != temp:
            raise RuntimeError(f"refusing to remove non-temp path: {resolved}")
        shutil.rmtree(path)


def tracked_files(repo: Path, commit: str) -> list[str]:
    raw = check(["git", "ls-tree", "-r", "-z", "--name-only", commit], repo, text=False)
    return [item.decode("utf-8") for item in raw.split(b"\0") if item]


def archive_source(repo: Path, commit: str, dest_parent: Path) -> Path:
    archive = check(["git", "archive", "--format=tar", "--prefix=source/", commit], repo, text=False)
    with tarfile.open(fileobj=__import__("io").BytesIO(archive), mode="r:") as tf:
        for member in tf.getmembers():
            if member.name.startswith("/") or ".." in Path(member.name).parts or member.issym() or member.islnk():
                raise RuntimeError(f"unsafe archive member: {member.name}")
        tf.extractall(dest_parent)
    return dest_parent / "source"


def import_commit_object(src: Path, dst: Path, commit: str) -> None:
    raw = check(["git", "cat-file", "commit", commit], src, text=False)
    written = check(["git", "hash-object", "-t", "commit", "-w", "--stdin"], dst, text=False, input_bytes=raw).decode("ascii").strip()
    if written != commit:
        raise RuntimeError(f"commit object hash mismatch: {commit} != {written}")


def write_minimal_config(git_dir: Path) -> None:
    (git_dir / "config").write_text(
        "[core]\n"
        "\trepositoryformatversion = 0\n"
        "\tfilemode = true\n"
        "\tbare = false\n"
        "\tlogallrefupdates = false\n"
        "\tautocrlf = false\n"
        "\teol = lf\n",
        encoding="utf-8",
        newline="\n",
    )


def clean_git_metadata(git_dir: Path) -> None:
    for rel in [
        "logs",
        "hooks",
        "branches",
        "remotes",
        "modules",
        "FETCH_HEAD",
        "ORIG_HEAD",
        "MERGE_HEAD",
        "CHERRY_PICK_HEAD",
        "REBASE_HEAD",
        "COMMIT_EDITMSG",
        "description",
        "objects/info/alternates",
    ]:
        path = git_dir / rel
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()
    for path in git_dir.glob("BISECT_*"):
        if path.is_file():
            path.unlink()
    write_minimal_config(git_dir)
    info = git_dir / "info"
    info.mkdir(exist_ok=True)
    (info / "exclude").write_text("\n".join(EXTRA_EXCLUDES) + "\n", encoding="utf-8", newline="\n")


def object_type_counts(repo: Path) -> dict[str, int]:
    counts = {"commit": 0, "tree": 0, "blob": 0, "tag": 0, "other": 0}
    proc = run(["git", "cat-file", "--batch-check=%(objecttype)"], repo, input_bytes="\n".join(reachable_objects(repo)).encode("ascii"), text=False)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode("utf-8", "replace"))
    for line in proc.stdout.decode("utf-8").splitlines():
        counts[line if line in counts else "other"] += 1
    return counts


def reachable_objects(repo: Path) -> list[str]:
    head = check(["git", "rev-parse", "HEAD"], repo, text=True).strip()
    raw = check(["git", "ls-tree", "-r", "-t", "HEAD"], repo, text=True)
    objects = [head]
    objects.extend(line.split()[2] for line in raw.splitlines() if line.strip())
    return sorted(set(objects))


def audit_git_context(source: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    git_dir = source / ".git"
    errors: list[str] = []
    config = (git_dir / "config").read_text(encoding="utf-8")
    config_lower = config.lower()
    for key in FORBIDDEN_CONFIG_KEYS:
        if key in config_lower:
            errors.append(f"forbidden_config:{key}")
    for rel in ["logs", "hooks", "remotes", "modules", "objects/info/alternates"]:
        if (git_dir / rel).exists():
            errors.append(f"forbidden_git_path:{rel}")
    abs_markers = [str(ROOT).replace("\\", "/").lower(), str(Path.home()).replace("\\", "/").lower()]
    git_text = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in git_dir.rglob("*")
        if p.is_file() and p.stat().st_size < 1024 * 1024 and p.suffix not in {".pack", ".idx"}
    ).replace("\\", "/").lower()
    for marker in abs_markers:
        if marker and marker in git_text:
            errors.append("absolute_local_path_in_git_metadata")
    head = check(["git", "rev-parse", "HEAD"], source).strip()
    tree = check(["git", "rev-parse", "HEAD^{tree}"], source).strip()
    status = check(["git", "status", "--porcelain"], source)
    files = check(["git", "ls-files"], source).splitlines()
    if head != manifest["head"]:
        errors.append("head_mismatch")
    if tree != manifest["tree"]:
        errors.append("tree_mismatch")
    if status.strip():
        errors.append("status_not_clean")
    if len(files) != manifest["tracked_file_count"]:
        errors.append("tracked_count_mismatch")
    for name, rev in manifest["protected_revisions"].items():
        proc = run(["git", "rev-parse", "--verify", f"{rev}^{{commit}}"], source)
        if proc.returncode != 0:
            errors.append(f"protected_revision_unresolvable:{name}")
    for name, tag in manifest["protected_tags"].items():
        proc = run(["git", "rev-parse", "--verify", f"{tag}^{{commit}}"], source)
        if proc.returncode != 0:
            errors.append(f"protected_tag_unresolvable:{name}")
    fsck = run(["git", "fsck", "--connectivity-only", "HEAD^{tree}"], source)
    if fsck.returncode != 0:
        errors.append("git_fsck_connectivity_failed")
    return {"valid": not errors, "errors": errors, "status": status, "fsck_stdout": fsck.stdout, "fsck_stderr": fsck.stderr}


def build_context(repo: Path, output: Path, branch_name: str = DEFAULT_BRANCH) -> dict[str, Any]:
    status = check(["git", "status", "--short", "--untracked-files=no"], repo)
    if status.strip():
        raise RuntimeError("source worktree tracked/staged changes must be clean before building portable Git context")
    head = check(["git", "rev-parse", "HEAD"], repo).strip()
    tree = check(["git", "rev-parse", "HEAD^{tree}"], repo).strip()
    tracked = tracked_files(repo, head)
    earliest = PROTECTED_REVISIONS["m9_freeze"]
    commits = [earliest] + check(["git", "rev-list", "--ancestry-path", "--reverse", f"{earliest}..HEAD"], repo).splitlines()
    if commits[-1] != head:
        raise RuntimeError("ancestry path does not terminate at HEAD")
    safe_rmtree(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="m11-gitctx-") as td:
        parent = Path(td)
        source = parent / "source"
        check(
            [
                "git",
                "-c",
                "core.autocrlf=false",
                "-c",
                "core.eol=lf",
                "clone",
                "--no-local",
                "--no-hardlinks",
                "--no-tags",
                "--depth",
                "1",
                "--branch",
                branch_name,
                repo.as_uri(),
                str(source),
            ],
            parent,
        )
        write_minimal_config(source / ".git")
        check(["git", "reset", "--hard", "HEAD"], source)
        actual_tree = check(["git", "rev-parse", "HEAD^{tree}"], source).strip()
        if actual_tree != tree:
            raise RuntimeError(f"current tree mismatch: {actual_tree} != {tree}")
        for commit in commits:
            import_commit_object(repo, source, commit)
        refs_heads = source / ".git" / "refs" / "heads"
        refs_heads.mkdir(parents=True, exist_ok=True)
        portable_branch = branch_name.replace("/", "-")
        (refs_heads / portable_branch).write_text(head + "\n", encoding="ascii", newline="\n")
        (source / ".git" / "HEAD").write_text(f"ref: refs/heads/{portable_branch}\n", encoding="ascii", newline="\n")
        (source / ".git" / "shallow").write_text(earliest + "\n", encoding="ascii")
        refs_protected = source / ".git" / "refs" / "m11-portable"
        refs_protected.mkdir(parents=True, exist_ok=True)
        for name, rev in PROTECTED_REVISIONS.items():
            (refs_protected / name).write_text(rev + "\n", encoding="ascii", newline="\n")
        refs_tags = source / ".git" / "refs" / "tags"
        refs_tags.mkdir(parents=True, exist_ok=True)
        for name, tag in PROTECTED_TAGS.items():
            commit = check(["git", "rev-parse", f"{tag}^{{commit}}"], repo).strip()
            (refs_tags / tag).write_text(commit + "\n", encoding="ascii", newline="\n")
        clean_git_metadata(source / ".git")
        count = check(["git", "count-objects", "-vH"], source)
        manifest = {
            "schema_version": "1.0",
            "builder": "build_m11_portable_git_context.py",
            "head": head,
            "tree": tree,
            "branch_ref": f"refs/heads/{portable_branch}",
            "tracked_file_count": len(tracked),
            "tracked_files_sha256": hashlib.sha256("\n".join(tracked).encode("utf-8")).hexdigest(),
            "protected_revisions": PROTECTED_REVISIONS,
            "protected_tags": PROTECTED_TAGS,
            "shallow_boundaries": [earliest],
            "included_commit_count": len(commits),
            "included_refs": [f"refs/heads/{portable_branch}", *(f"refs/m11-portable/{k}" for k in PROTECTED_REVISIONS), *(f"refs/tags/{v}" for v in PROTECTED_TAGS.values())],
            "object_counts": object_type_counts(source),
            "count_objects": count,
            "remote_present": False,
            "reflog_present": False,
            "alternates_present": False,
            "hooks_present": False,
        }
        audit = audit_git_context(source, manifest)
        manifest["audit"] = audit
        if not audit["valid"]:
            raise RuntimeError("portable Git context audit failed: " + json.dumps(audit, sort_keys=True))
        (source / ".git" / "m11_portable_git_context_manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        shutil.copytree(source, output)
    manifest["git_dir_sha256"] = hashlib.sha256(
        "\n".join(f"{p.relative_to(output).as_posix()}:{sha256(p)}" for p in sorted((output / ".git").rglob("*")) if p.is_file()).encode("utf-8")
    ).hexdigest()
    (output / ".git" / "m11_portable_git_context_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(ROOT))
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    manifest = build_context(Path(args.repo).resolve(), Path(args.output).resolve())
    print(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
