import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_v8r1_packager_rejects_missing_required_evidence(tmp_path):
    archive = tmp_path / "result.tar.gz"
    proc = subprocess.run(
        [sys.executable, "scripts/package_m11_v8r1_results.py", str(tmp_path), str(archive)],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )
    assert proc.returncode == 2
    assert "missing_required" in proc.stdout
    assert not archive.exists()
