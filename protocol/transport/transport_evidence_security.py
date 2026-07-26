"""Non-sensitive evidence file scanner used by the V8 local evidence runner."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_BAD_KEY = re.compile(r"^(payload|raw_payload|request_body|response_body|candidate|memory_text|prompt|completion|secret|token|password|private_key|absolute_path|host|ip_address)$", re.I)
# An IPv4 address must be delimited from version/package characters.  Kernel
# releases such as ``6.6.0-132.0.0.111.oe2403sp3`` are public platform
# identity, not a network address, while a standalone ``192.168.77.2`` is
# still prohibited from public evidence.
_BAD_VALUE = re.compile(r"(?:[A-Za-z]:\\|/home/|/Users/|(?<![A-Za-z0-9_.-])(?:\d{1,3}\.){3}\d{1,3}(?![A-Za-z0-9_.-])|BEGIN (?:RSA )?PRIVATE KEY)")
_ALLOWED = {"payload_sha256", "wire_byte_count"}


def scan_evidence(paths: list[Path]) -> dict[str, Any]:
    issues: list[dict[str, str]] = []
    for path in paths:
        try:
            values = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.suffix == ".jsonl" else [json.loads(path.read_text(encoding="utf-8"))]
        except (OSError, ValueError):
            issues.append({"file": path.name, "kind": "unreadable"}); continue
        def walk(value: Any) -> None:
            if isinstance(value, dict):
                for key, item in value.items():
                    if key not in _ALLOWED and _BAD_KEY.match(key): issues.append({"file": path.name, "kind": "forbidden_field"})
                    walk(item)
            elif isinstance(value, list):
                for item in value: walk(item)
            elif isinstance(value, str) and _BAD_VALUE.search(value): issues.append({"file": path.name, "kind": "sensitive_value"})
        for value in values: walk(value)
    return {"valid": not issues, "issue_count": len(issues), "issues": issues}
