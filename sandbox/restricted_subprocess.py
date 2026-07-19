from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

from sandbox.base import SandboxResult
from sandbox.policy import SandboxPolicy
from sandbox.result_sanitizer import sanitize_failure


class RestrictedSubprocessSandbox:
    def __init__(self, policy: SandboxPolicy | None = None) -> None:
        self.policy = policy or SandboxPolicy()

    def run_python(self, code: str) -> SandboxResult:
        blocked = ["import socket", "import os", "subprocess", "os.environ", "eval(", "exec("]
        if any(token in code for token in blocked):
            return SandboxResult("blocked", "", "blocked by static public sandbox policy", self.policy.capability_level, "static_policy")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "candidate_test.py"
            path.write_text(code, encoding="utf-8")
            try:
                proc = subprocess.run(
                    [sys.executable, str(path)],
                    cwd=tmp,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=self.policy.wall_time_seconds,
                )
                stdout = proc.stdout[: self.policy.output_bytes]
                status = "passed" if proc.returncode == 0 else "failed"
                reason = None
                if len(proc.stdout.encode("utf-8", "ignore")) > self.policy.output_bytes:
                    status = "limited"
                    reason = "output_limit"
                return SandboxResult(status, stdout, sanitize_failure(proc.stderr), self.policy.capability_level, reason)
            except subprocess.TimeoutExpired as exc:
                return SandboxResult("limited", (exc.stdout or "")[: self.policy.output_bytes], "timeout", self.policy.capability_level, "timeout")
