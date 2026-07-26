"""Compile minimal executor prompts from resolved V3 semantic objects."""

from __future__ import annotations

import json
import hashlib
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
    ]
    if task.get("signature"):
        lines.append("Signature: " + str(task["signature"]))
    lines.append("Description: " + str(task["description"]))
    if semantic.get("state") is not None:
        lines.append("State: " + json.dumps(semantic["state"], ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    if semantic.get("memory"):
        lines.append("Reusable public memory: " + json.dumps(semantic["memory"], ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return "\n".join(lines)


def _sha(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def prompt_semantic_coverage(semantic: dict[str, Any], prompt: str) -> dict[str, Any]:
    """Audit that the compiled prompt preserves task semantics losslessly."""
    public_value(semantic)
    task = semantic["task"]
    required = {
        "function_name": str(task.get("function_name", "")),
        "signature": str(task.get("signature", "")),
        "description": str(task.get("description", "")),
    }
    preserved = {name: bool(value and value in prompt) for name, value in required.items()}
    blocked_control = ("handshake", "compact_protocol", "registry", "capability_", "sender", "receiver")
    omitted = sum(1 for ok in preserved.values() if not ok)
    control_leak = any(value in prompt.lower() for value in blocked_control)
    description = required["description"]
    memory = list(semantic.get("memory") or [])
    return {
        "required_task_fields_preserved": all(preserved.values()) and not control_leak,
        "full_description_preserved": preserved["description"],
        "prompt_semantic_coverage_rate": 1.0 if all(preserved.values()) and not control_leak else (sum(preserved.values()) / len(preserved)),
        "task_description_sha256": _sha(description),
        "compiled_description_sha256": _sha(description) if preserved["description"] else _sha(""),
        "compiler_fallback_used": False,
        "omitted_required_field_count": omitted + int(control_leak),
        "function_name_preserved": preserved["function_name"],
        "signature_preserved": preserved["signature"],
        "description_preserved": preserved["description"],
        "control_fields_excluded": not control_leak,
        "memory_count": len(memory),
        "memory_injected_bytes": len(canonical(memory).encode("utf-8")) if memory else 0,
    }


def _memory_conflicts(task: dict[str, Any], memory: list[dict[str, Any]]) -> bool:
    """Conservatively reject memory that contradicts task-specific names."""
    text = json.dumps(memory, ensure_ascii=False).lower()
    function_name = str(task.get("function_name", "")).lower()
    return bool(function_name and f"not {function_name}" in text)


def compile_safe_executor_prompt(semantic: dict[str, Any], *, memory_token_budget: int = 128) -> tuple[str, dict[str, Any]]:
    """Compile a lossless task prompt; trim only optional memory on risk."""
    public_value(semantic)
    safe_semantic = dict(semantic)
    task = safe_semantic["task"]
    memory = list(safe_semantic.get("memory") or [])
    fallback = False
    if _memory_conflicts(task, memory):
        memory = []
        fallback = True
    memory_text = json.dumps(memory, ensure_ascii=False, sort_keys=True, separators=(",", ":")) if memory else ""
    if memory_text and len(memory_text.split()) > memory_token_budget:
        memory = []
        fallback = True
    safe_semantic["memory"] = memory
    prompt = compile_executor_prompt(safe_semantic)
    audit = prompt_semantic_coverage(safe_semantic, prompt)
    abnormal = len(prompt) < len(str(task.get("description", ""))) or audit["prompt_semantic_coverage_rate"] < 1.0
    if abnormal:
        safe_semantic["memory"] = []
        prompt = compile_executor_prompt(safe_semantic)
        audit = prompt_semantic_coverage(safe_semantic, prompt)
        fallback = True
    audit["compiler_fallback_used"] = fallback or abnormal
    audit["memory_conflict_detected"] = _memory_conflicts(task, list(semantic.get("memory") or []))
    audit["memory_count"] = len(memory)
    audit["memory_injected_bytes"] = len(canonical(memory).encode("utf-8")) if memory else 0
    return prompt, audit
