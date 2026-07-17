"""Compile minimal executor prompts from resolved V3 semantic objects."""

from __future__ import annotations

import json
from typing import Any

from protocol.session_registry import canonical, public_value


def semantic_hash(value: dict[str, Any]) -> str:
    """Return a stable semantic hash shared by Text and Protocol variants."""
    import hashlib

    public_value(value)
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def compile_executor_prompt(semantic: dict[str, Any]) -> str:
    """Render only task, state and accepted memory semantics for the model."""
    public_value(semantic)
    task = semantic["task"]
    lines = [
        "Solve the public Python task.",
        "Task ID: " + str(task["task_id"]),
        "Function: " + str(task["function_name"]),
        "Description: " + str(task["description"]),
    ]
    if semantic.get("state") is not None:
        lines.append("State: " + json.dumps(semantic["state"], ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    if semantic.get("memory"):
        lines.append("Reusable public memory: " + json.dumps(semantic["memory"], ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return "\n".join(lines)
