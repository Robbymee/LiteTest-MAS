from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import tarfile
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any


ALLOWED_SOURCE_TYPES = {
    "immutable_prior_gate_fixture",
    "tracked_artifact",
    "deterministically_generated_from_tracked_inputs",
    "verified_external_snapshot",
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def load_manifest(path: Path) -> dict[str, Any]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("source_type") not in ALLOWED_SOURCE_TYPES:
        raise ValueError("unsupported dataset source_type")
    if manifest.get("created_from_dirty_workspace") is not False:
        raise ValueError("manifest must not originate from dirty workspace")
    for key in ("source_member_paths", "source_member_sha256", "derived_file_paths", "derived_file_sha256", "required_task_ids"):
        if key not in manifest:
            raise ValueError(f"manifest missing {key}")
    for value in list(manifest["source_member_paths"]) + list(manifest["derived_file_paths"]):
        if Path(value).is_absolute() or ".." in PurePosixPath(value).parts:
            raise ValueError(f"unsafe manifest path: {value}")
    return manifest


def safe_member(member: tarfile.TarInfo) -> None:
    name = member.name.replace("\\", "/")
    parts = PurePosixPath(name).parts
    if name.startswith("/") or ".." in parts:
        raise ValueError(f"unsafe tar member path: {name}")
    if member.issym() or member.islnk() or member.isdev() or member.isfifo():
        raise ValueError(f"unsafe tar member type: {name}")


def read_bundle_members(bundle: Path, manifest: dict[str, Any], expected_bundle_sha256: str) -> dict[str, bytes]:
    actual = sha256_file(bundle)
    if actual.lower() != expected_bundle_sha256.lower():
        raise ValueError("source bundle SHA256 mismatch")
    wanted = set(manifest["source_member_paths"])
    found: dict[str, bytes] = {}
    with tarfile.open(bundle, "r:gz") as tf:
        for member in tf.getmembers():
            safe_member(member)
            name = member.name.replace("\\", "/")
            if name not in wanted:
                continue
            if not member.isfile():
                raise ValueError(f"whitelisted member is not a regular file: {name}")
            handle = tf.extractfile(member)
            if handle is None:
                raise ValueError(f"unable to read member: {name}")
            data = handle.read()
            expected = manifest["source_member_sha256"].get(name)
            if sha256_bytes(data).lower() != str(expected).lower():
                raise ValueError(f"member SHA256 mismatch: {name}")
            found[name] = data
    missing = sorted(wanted - set(found))
    if missing:
        raise ValueError("missing whitelisted members: " + ",".join(missing))
    return found


def parse_jsonl(data: bytes, path: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, line in enumerate(data.decode("utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        row = json.loads(line)
        required = {"task_id", "source_dataset", "source_task_id", "task_description", "function_name", "signature", "agent_visible_context"}
        missing = required - set(row)
        if missing:
            raise ValueError(f"{path}:{index} schema missing {sorted(missing)}")
        task_id = str(row["task_id"])
        if task_id in seen:
            raise ValueError(f"duplicate task_id: {task_id}")
        seen.add(task_id)
        if path.endswith("mbpp_tasks.jsonl") and not task_id.startswith("mbpp_sanitized:"):
            raise ValueError(f"unexpected MBPP task_id: {task_id}")
        if path.endswith("humaneval_plus_tasks.jsonl") and not task_id.startswith("humaneval_plus:HumanEval/"):
            raise ValueError(f"unexpected HumanEval+ task_id: {task_id}")
        visible = row.get("agent_visible_context")
        if not isinstance(visible, dict) or "task_description" not in visible:
            raise ValueError(f"{path}:{index} invalid agent_visible_context")
        rows.append(row)
    return rows


def validate_derived_files(data_by_member: dict[str, bytes], manifest: dict[str, Any]) -> dict[str, Any]:
    rows_by_path: dict[str, list[dict[str, Any]]] = {}
    for member, derived in zip(manifest["source_member_paths"], manifest["derived_file_paths"]):
        data = data_by_member[member]
        if sha256_bytes(data).lower() != str(manifest["derived_file_sha256"][derived]).lower():
            raise ValueError(f"derived file SHA256 mismatch: {derived}")
        rows_by_path[derived] = parse_jsonl(data, derived) if derived.endswith(".jsonl") else []
    all_ids = {str(row["task_id"]) for rows in rows_by_path.values() for row in rows}
    required_ids = set(map(str, manifest["required_task_ids"]))
    missing = sorted(required_ids - all_ids)
    if missing:
        raise ValueError("required task IDs missing: " + ",".join(missing))
    expected_hash = manifest.get("required_task_ids_sha256")
    actual_hash = sha256_bytes("\n".join(sorted(required_ids)).encode("utf-8"))
    if expected_hash and actual_hash.lower() != str(expected_hash).lower():
        raise ValueError("required task ID hash mismatch")
    return {
        "record_counts": {path: len(rows) for path, rows in rows_by_path.items()},
        "required_task_coverage": "complete",
        "required_task_count": len(required_ids),
        "required_task_ids_sha256": actual_hash,
    }


def materialize(bundle: Path, expected_bundle_sha256: str, manifest_path: Path, target_root: Path, receipt_path: Path) -> dict[str, Any]:
    manifest = load_manifest(manifest_path)
    data = read_bundle_members(bundle, manifest, expected_bundle_sha256)
    validation = validate_derived_files(data, manifest)
    target_root = target_root.resolve()
    tmp_parent = target_root / "runs" / "m11" / "stage2_5_openeuler_v7_build_20260722"
    tmp_parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="m11-dataset-materialize-", dir=str(tmp_parent)))
    written: list[dict[str, Any]] = []
    try:
        for member, rel in zip(manifest["source_member_paths"], manifest["derived_file_paths"]):
            dest_rel = PurePosixPath(rel)
            dest = tmp.joinpath(*dest_rel.parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data[member])
        for rel in manifest["derived_file_paths"]:
            src = tmp.joinpath(*PurePosixPath(rel).parts)
            dest = target_root.joinpath(*PurePosixPath(rel).parts)
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.replace(src, dest)
            written.append({"relative_path": rel, "sha256": sha256_file(dest), "size": dest.stat().st_size})
        receipt = {
            "schema_version": "m11.processed_dataset.materialization_receipt.v1",
            "source_type": manifest["source_type"],
            "source_artifact_sha256": expected_bundle_sha256.lower(),
            "manifest_sha256": sha256_file(manifest_path),
            "materialized_files": written,
            **validation,
        }
        receipt_path.parent.mkdir(parents=True, exist_ok=True)
        receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return receipt
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def remove_materialized(receipt_path: Path, target_root: Path) -> dict[str, Any]:
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    removed: list[str] = []
    for item in receipt.get("materialized_files", []):
        rel = item["relative_path"]
        if Path(rel).is_absolute() or ".." in PurePosixPath(rel).parts:
            raise ValueError(f"unsafe receipt path: {rel}")
        path = target_root.joinpath(*PurePosixPath(rel).parts)
        if not path.exists():
            continue
        if sha256_file(path).lower() != str(item["sha256"]).lower():
            raise ValueError(f"materialized file changed; refusing removal: {rel}")
        path.unlink()
        removed.append(rel)
    result = {"removed": removed, "removed_count": len(removed)}
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Materialize verified M11 processed test datasets from a prior gate bundle.")
    parser.add_argument("--source-bundle", required=False)
    parser.add_argument("--expected-bundle-sha256", required=False)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--target-root", required=True)
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--remove-materialized", action="store_true")
    parser.add_argument("--receipt", default="runs/m11/stage2_5_openeuler_v7_build_20260722/local_dataset_materialization_receipt.json")
    args = parser.parse_args()
    target_root = Path(args.target_root)
    receipt_path = target_root / args.receipt
    try:
        if args.remove_materialized:
            remove_materialized(receipt_path, target_root)
            return 0
        if not args.source_bundle or not args.expected_bundle_sha256:
            raise ValueError("--source-bundle and --expected-bundle-sha256 are required")
        manifest = load_manifest(Path(args.manifest))
        data = read_bundle_members(Path(args.source_bundle), manifest, args.expected_bundle_sha256)
        validation = validate_derived_files(data, manifest)
        if args.verify_only:
            print(json.dumps({"valid": True, **validation}, ensure_ascii=False, sort_keys=True))
            return 0
        receipt = materialize(Path(args.source_bundle), args.expected_bundle_sha256, Path(args.manifest), target_root, receipt_path)
        print(json.dumps({"valid": True, "receipt": args.receipt, "materialized_count": len(receipt["materialized_files"])}, ensure_ascii=False, sort_keys=True))
        return 0
    except Exception as exc:
        print(json.dumps({"valid": False, "error": type(exc).__name__, "message": str(exc)}, ensure_ascii=False, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
