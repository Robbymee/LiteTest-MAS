"""Run local M10 prompt counterfactuals for one public task."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.m10_runner import LlamaTokenCounter, _private_task_lookup, load_sequences
from generation.candidate_parser import parse_candidate
from llm.config import LLMConfig, create_backend
from llm.models import LLMMessage, LLMRequest
from runtime.prompt_compiler import compile_executor_prompt, compile_safe_executor_prompt, prompt_semantic_coverage, semantic_hash
from sandbox.private_eval import evaluate_private


def _sha(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _semantic(task: Any, memory: list[dict[str, str]]) -> dict[str, Any]:
    return {
        "task": {
            "task_id": task.task_id,
            "function_name": task.function_name,
            "signature": task.signature,
            "description": task.description,
        },
        "state": {"phase": "generation", "progress_code": 9, "retry_count": 0, "error_code": "none"},
        "memory": memory,
    }


def build_variants(task: Any) -> dict[str, tuple[str, dict[str, Any], list[dict[str, str]], bool, str, bool]]:
    memory = [{"summary": "reuse public boundary checks", "provenance": "selected-group-manifest"}]
    variants: dict[str, tuple[str, dict[str, Any], list[dict[str, str]], bool, str, bool]] = {}
    variants["A_c3_original_prompt"] = ("C3 original prompt", _semantic(task, memory), memory, False, "c3_reference", False)
    variants["B_current_c4"] = ("Current C4 sparse prompt", _semantic(task, []), [], False, "sparse_routing_no_memory", False)
    variants["C_c4_full_description_no_memory"] = ("C4 full task, memory disabled", _semantic(task, []), [], False, "memory_disabled", False)
    variants["D_c4_full_description_with_memory"] = ("C4 full task with memory", _semantic(task, memory), memory, False, "memory_enabled", False)
    variants["E_c4_disable_novelty_gate"] = ("C4 novelty gate disabled", _semantic(task, memory), memory, False, "novelty_gate_disabled", False)
    variants["F_c4_disable_sparse_routing"] = ("C4 sparse routing disabled", _semantic(task, memory), memory, False, "sparse_routing_disabled", False)
    variants["G_c4_disable_memory_injection"] = ("C4 memory injection disabled", _semantic(task, []), [], False, "memory_injection_disabled", False)
    variants["H_c4_safe_compiler"] = ("C4 safe compiler", _semantic(task, memory), memory, True, "safe_compiler", False)
    return variants


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-tokens", type=int, default=256)
    args = parser.parse_args()

    output = Path(args.output_dir)
    if output.exists():
        raise SystemExit("output directory already exists")
    (output / "prompts").mkdir(parents=True)
    tokenizer = LlamaTokenCounter()
    if tokenizer.source == "unavailable":
        raise SystemExit("M10_TOKENIZER_PATH is required")
    tasks = {task.task_id: task for task in load_sequences(ROOT)["mbpp"]}
    task = tasks[args.task_id]
    private = _private_task_lookup(ROOT, "mbpp")[args.task_id]
    backend = create_backend(LLMConfig.from_env())
    rows = []
    for name, (label, semantic, memory, safe, decision, fallback_expected) in build_variants(task).items():
        if safe:
            prompt, audit = compile_safe_executor_prompt(semantic)
        else:
            prompt = compile_executor_prompt(semantic)
            audit = prompt_semantic_coverage(semantic, prompt)
        (output / "prompts" / f"{name}.txt").write_text(prompt, encoding="utf-8")
        started = time.perf_counter()
        response = backend.generate(
            LLMRequest(
                (LLMMessage("system", "You are a Python benchmark solver. Return code only."), LLMMessage("user", prompt)),
                backend.model,
                temperature=0,
                max_tokens=args.max_tokens,
                seed=args.seed,
            )
        )
        artifact = parse_candidate(response.text, task.function_name)
        if artifact["parse_status"] == "success":
            evaluation = evaluate_private(private, artifact["candidate_code"])
            success = bool(evaluation["task_success"])
            official_count = evaluation["official_test_count"]
            official_pass = evaluation["official_test_pass_count"]
        else:
            success = False
            official_count = 0
            official_pass = 0
        rows.append({
            "variant": name,
            "label": label,
            "prompt_sha256": _sha(prompt),
            "prompt_tokens": tokenizer.count(prompt),
            "task_success": success,
            "official_test_count": official_count,
            "official_test_pass_count": official_pass,
            "memory_injected_tokens": tokenizer.count(json.dumps(memory, ensure_ascii=False, sort_keys=True)) if memory else 0,
            "memory_count": len(memory),
            "semantic_hash": semantic_hash(semantic),
            "semantic_coverage": audit["prompt_semantic_coverage_rate"],
            "compiler_fallback": audit["compiler_fallback_used"],
            "routing_gate_decision": decision,
            "provider_latency_seconds": response.latency_seconds,
            "total_wall_time": time.perf_counter() - started,
            "parse_status": artifact["parse_status"],
            "candidate_sha256": artifact.get("candidate_sha256", "unavailable"),
            "failure_category": "passed" if success else ("parse_" + artifact["parse_status"] if artifact["parse_status"] != "success" else "official_test_failure"),
        })
    backend.close()
    (output / "summary.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"task_id": args.task_id, "variant_count": len(rows), "output_dir": str(output)}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
