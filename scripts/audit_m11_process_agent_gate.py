from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from llm.models import LLMResponse, LLMUsage
from runtime.process_agent_runtime import ProcessAgentRuntime


class GateMockBackend:
    model = "mock-worker"

    def generate(self, request):
        role = request.metadata["m11_role"]
        return LLMResponse(role, self.model, "mock", request.request_id, "stop", LLMUsage(1, 1, 2, True, "mock"), 0.0, False, None)


def make_backend():
    return GateMockBackend()


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("runs/m11/stage2_windows_offline_gate_20260720/process_agent_gate.json"))
    args = parser.parse_args()
    result = ProcessAgentRuntime(make_backend).run_mock_chain()
    result["valid"] = result["unique_agent_process_count"] >= 5 and len({trace["request_id"] for trace in result["traces"]}) == len(result["traces"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
