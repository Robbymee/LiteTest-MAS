#!/usr/bin/env bash
set -euo pipefail

RUN_LLM_EXPERIMENT=0
if [[ "${1:-}" == "--run-llm-experiment" ]]; then
  RUN_LLM_EXPERIMENT=1
fi

export PYTHONPATH="$PWD:${PYTHONPATH:-}"

python3 scripts/verify_m10_public_results.py
python3 scripts/audit_m10_communication.py --records runs/m10/openeuler_formal_cross_dataset_240_20260720/records.jsonl --expected-records 240 >/dev/null
python3 scripts/aggregate_m10_results.py --records runs/m10/openeuler_formal_cross_dataset_240_20260720/records.jsonl --spec experiments/m10_formal_spec.json --output runs/m10/openeuler_formal_cross_dataset_240_20260720/aggregate.rebuilt.json --bootstrap-iterations 2000 --cluster-key task_id
python3 scripts/build_m10_figures.py --aggregate runs/m10/openeuler_formal_cross_dataset_240_20260720/aggregate.json --output-dir reports/m10/openeuler-formal-cross-dataset-figures-20260720

if [[ "$RUN_LLM_EXPERIMENT" == "1" ]]; then
  echo "Real LLM rerun requested. Runner and model service may be separated via OpenAI-compatible API."
  echo "Ensure identical model artifact, tokenizer, and non-existing output directory."
  python3 experiments/m10_runner.py --backend openai_compatible --spec experiments/m10_formal_spec.json --formal --dry-run --output-dir runs/m10/openeuler_formal_cross_dataset_240_rerun
else
  echo "Public verification complete. No model requests were sent."
fi
