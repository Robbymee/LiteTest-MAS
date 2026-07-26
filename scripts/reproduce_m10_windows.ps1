param(
  [switch]$RunLlmExperiment
)

$ErrorActionPreference = "Stop"
$env:PYTHONPATH = "$PWD;$env:PYTHONPATH"

python scripts/verify_m10_public_results.py
python scripts/audit_m10_communication.py --records runs/m10/formal_cross_dataset_240_20260719/records.jsonl --expected-records 240 | Out-Null
python scripts/aggregate_m10_results.py --records runs/m10/formal_cross_dataset_240_20260719/records.jsonl --spec experiments/m10_formal_spec.json --output runs/m10/formal_cross_dataset_240_20260719/aggregate.rebuilt.json --bootstrap-iterations 2000 --cluster-key task_id
python scripts/build_m10_figures.py --aggregate runs/m10/formal_cross_dataset_240_20260719/aggregate.json --output-dir reports/m10/formal-cross-dataset-figures-20260719

if ($RunLlmExperiment) {
  Write-Host "Real LLM rerun requested. Ensure identical model artifact, tokenizer, and non-existing output directory."
  python experiments/m10_runner.py --backend openai_compatible --spec experiments/m10_formal_spec.json --formal --dry-run --output-dir runs/m10/formal_cross_dataset_240_rerun
} else {
  Write-Host "Public verification complete. No model requests were sent."
}
