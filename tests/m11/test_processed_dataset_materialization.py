from __future__ import annotations

import io
import json
import tarfile
from pathlib import Path

import pytest

from scripts.materialize_m11_processed_test_dataset import (
    load_manifest,
    materialize,
    read_bundle_members,
    validate_derived_files,
)


def _row(task_id: str, dataset: str = "mbpp_sanitized") -> dict:
    return {
        "task_id": task_id,
        "source_dataset": dataset,
        "source_task_id": task_id.split(":", 1)[1],
        "task_description": "public task",
        "function_name": "f",
        "signature": "f(x)",
        "agent_visible_context": {"task_description": "public task"},
    }


def _jsonl(rows: list[dict]) -> bytes:
    return "".join(json.dumps(row, sort_keys=True) + "\n" for row in rows).encode()


def _bundle(path: Path, members: dict[str, bytes], *, symlink: bool = False) -> None:
    with tarfile.open(path, "w:gz") as tf:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            if symlink:
                info.type = tarfile.SYMTYPE
                info.linkname = "target"
                tf.addfile(info)
            else:
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))


def _manifest(tmp_path: Path, bundle: Path, data: bytes, *, task_id: str = "mbpp_sanitized:591", source_type: str = "immutable_prior_gate_fixture", member: str = "bundle/source/datasets/processed/mbpp/mbpp_tasks.jsonl") -> Path:
    import hashlib

    manifest = {
        "schema_version": "m11.processed_test_dataset.v1",
        "logical_name": "test",
        "source_type": source_type,
        "source_member_paths": [member],
        "source_member_sha256": {member: hashlib.sha256(data).hexdigest()},
        "derived_file_paths": ["datasets/processed/mbpp/mbpp_tasks.jsonl"],
        "derived_file_sha256": {"datasets/processed/mbpp/mbpp_tasks.jsonl": hashlib.sha256(data).hexdigest()},
        "required_task_ids": [task_id],
        "required_task_ids_sha256": hashlib.sha256(task_id.encode()).hexdigest(),
        "created_from_dirty_workspace": False,
    }
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return path


def test_materializer_accepts_verified_bundle(tmp_path: Path):
    data = _jsonl([_row("mbpp_sanitized:591")])
    member = "bundle/source/datasets/processed/mbpp/mbpp_tasks.jsonl"
    bundle = tmp_path / "bundle.tar.gz"
    _bundle(bundle, {member: data})
    manifest = _manifest(tmp_path, bundle, data, member=member)
    receipt = materialize(bundle, __import__("hashlib").sha256(bundle.read_bytes()).hexdigest(), manifest, tmp_path, tmp_path / "receipt.json")
    assert receipt["required_task_coverage"] == "complete"
    assert (tmp_path / "datasets/processed/mbpp/mbpp_tasks.jsonl").is_file()


def test_rejects_bundle_sha_error(tmp_path: Path):
    data = _jsonl([_row("mbpp_sanitized:591")])
    bundle = tmp_path / "bundle.tar.gz"
    _bundle(bundle, {"bundle/source/datasets/processed/mbpp/mbpp_tasks.jsonl": data})
    manifest = _manifest(tmp_path, bundle, data)
    with pytest.raises(ValueError, match="bundle SHA256 mismatch"):
        read_bundle_members(bundle, manifest=json.loads(manifest.read_text()), expected_bundle_sha256="0" * 64)


def test_rejects_member_sha_error(tmp_path: Path):
    data = _jsonl([_row("mbpp_sanitized:591")])
    bundle = tmp_path / "bundle.tar.gz"
    _bundle(bundle, {"bundle/source/datasets/processed/mbpp/mbpp_tasks.jsonl": data})
    manifest = json.loads(_manifest(tmp_path, bundle, data).read_text())
    manifest["source_member_sha256"]["bundle/source/datasets/processed/mbpp/mbpp_tasks.jsonl"] = "0" * 64
    with pytest.raises(ValueError, match="member SHA256 mismatch"):
        read_bundle_members(bundle, manifest, __import__("hashlib").sha256(bundle.read_bytes()).hexdigest())


def test_rejects_missing_required_mbpp_and_humaneval_tasks(tmp_path: Path):
    data = _jsonl([_row("mbpp_sanitized:101")])
    manifest = json.loads(_manifest(tmp_path, tmp_path / "b", data, task_id="mbpp_sanitized:591").read_text())
    with pytest.raises(ValueError, match="required task IDs missing"):
        validate_derived_files({"bundle/source/datasets/processed/mbpp/mbpp_tasks.jsonl": data}, manifest)
    hv_data = _jsonl([_row("humaneval_plus:HumanEval/1", "humaneval_plus")])
    hv_manifest = json.loads(_manifest(tmp_path, tmp_path / "b", hv_data, task_id="humaneval_plus:HumanEval/27").read_text())
    hv_manifest["derived_file_paths"] = ["datasets/processed/humaneval_plus/humaneval_plus_tasks.jsonl"]
    hv_manifest["derived_file_sha256"] = {"datasets/processed/humaneval_plus/humaneval_plus_tasks.jsonl": __import__("hashlib").sha256(hv_data).hexdigest()}
    with pytest.raises(ValueError, match="required task IDs missing"):
        validate_derived_files({"bundle/source/datasets/processed/mbpp/mbpp_tasks.jsonl": hv_data}, hv_manifest)


def test_rejects_duplicate_task_id_and_schema_mismatch(tmp_path: Path):
    dup = _jsonl([_row("mbpp_sanitized:591"), _row("mbpp_sanitized:591")])
    manifest = json.loads(_manifest(tmp_path, tmp_path / "b", dup).read_text())
    with pytest.raises(ValueError, match="duplicate task_id"):
        validate_derived_files({"bundle/source/datasets/processed/mbpp/mbpp_tasks.jsonl": dup}, manifest)
    bad = (json.dumps({"task_id": "mbpp_sanitized:591"}) + "\n").encode()
    bad_manifest = json.loads(_manifest(tmp_path, tmp_path / "b", bad).read_text())
    with pytest.raises(ValueError, match="schema missing"):
        validate_derived_files({"bundle/source/datasets/processed/mbpp/mbpp_tasks.jsonl": bad}, bad_manifest)


def test_rejects_synthetic_untracked_path_traversal_and_symlink(tmp_path: Path):
    data = _jsonl([_row("mbpp_sanitized:591")])
    with pytest.raises(ValueError, match="unsupported dataset source_type"):
        load_manifest(_manifest(tmp_path, tmp_path / "b", data, source_type="synthetic_substitute"))
    with pytest.raises(ValueError, match="unsupported dataset source_type"):
        load_manifest(_manifest(tmp_path, tmp_path / "b", data, source_type="untracked_local_only"))
    manifest_path = _manifest(tmp_path, tmp_path / "b", data)
    manifest = json.loads(manifest_path.read_text())
    manifest["source_member_paths"] = ["../escape"]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="unsafe manifest path"):
        load_manifest(manifest_path)
    bundle = tmp_path / "symlink.tar.gz"
    _bundle(bundle, {"bundle/source/datasets/processed/mbpp/mbpp_tasks.jsonl": data}, symlink=True)
    good_manifest = json.loads(_manifest(tmp_path, bundle, data).read_text())
    with pytest.raises(ValueError, match="unsafe tar member type"):
        read_bundle_members(bundle, good_manifest, __import__("hashlib").sha256(bundle.read_bytes()).hexdigest())
