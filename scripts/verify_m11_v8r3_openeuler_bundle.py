"""Offline structural verifier for a V8R3R2 Linux bundle."""
from __future__ import annotations

import argparse
import hashlib
import json
import tarfile
import tempfile
from pathlib import Path


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("bundle", type=Path); args = parser.parse_args()
    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="m11-v8r3-verify-") as raw:
        root = Path(raw)
        with tarfile.open(args.bundle, "r:gz") as archive:
            members = archive.getmembers(); tops = {item.name.split("/", 1)[0] for item in members if item.name}
            if tops != {"m11_openeuler_v8r3r3_bundle_20260725"}: errors.append("top_level")
            for item in members:
                if item.name.startswith("/") or ".." in Path(item.name).parts or item.issym() or item.islnk() or item.isdev() or item.isfifo(): errors.append("unsafe_member"); break
            archive.extractall(root, filter="data")
        bundle = root / "m11_openeuler_v8r3r3_bundle_20260725"
        for line in (bundle / "CHECKSUMS.sha256").read_text(encoding="utf-8").splitlines():
            expected, rel = line.split("  ", 1); path = bundle / rel
            if not path.is_file() or digest(path) != expected: errors.append("checksum:" + rel)
        manifest = json.loads((bundle / "MANIFEST.json").read_text(encoding="utf-8"))
        wheels = json.loads((bundle / "WHEELHOUSE_MANIFEST.json").read_text(encoding="utf-8"))["wheels"]
        if len(wheels) != 7 or any(not (bundle / "wheels" / row["filename"]).is_file() for row in wheels): errors.append("wheelhouse")
        if manifest.get("provider_topology") != "windows_hosted_provider_remote_client": errors.append("provider_topology")
        if not (bundle / "source/scripts/run_m11_v8r3_formal.py").is_file() or not (bundle / "source/scripts/verify_m11_v8r3_formal.py").is_file(): errors.append("entrypoints")
    report = {"schema": "m11.v8r3.bundle_verifier.v1", "valid": not errors, "errors": sorted(set(errors))}
    print(json.dumps(report, sort_keys=True)); return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
