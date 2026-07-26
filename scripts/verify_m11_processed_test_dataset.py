from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.materialize_m11_processed_test_dataset import (
    load_manifest,
    read_bundle_members,
    validate_derived_files,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify the M11 processed dataset provenance manifest and source bundle.")
    parser.add_argument("--source-bundle", required=True)
    parser.add_argument("--expected-bundle-sha256", required=True)
    parser.add_argument("--manifest", required=True)
    args = parser.parse_args()
    try:
        manifest = load_manifest(Path(args.manifest))
        if manifest.get("source_type") in {"untracked_local_only", "synthetic_substitute", "unknown", "downloaded_unpinned"}:
            raise ValueError("prohibited source_type")
        data = read_bundle_members(Path(args.source_bundle), manifest, args.expected_bundle_sha256)
        validation = validate_derived_files(data, manifest)
        print(json.dumps({"valid": True, "source_type": manifest["source_type"], **validation}, ensure_ascii=False, sort_keys=True))
        return 0
    except Exception as exc:
        print(json.dumps({"valid": False, "error": type(exc).__name__, "message": str(exc)}, ensure_ascii=False, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
