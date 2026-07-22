# M11 openEuler Gate V7 Report

## Scope

V7 integrates the previously isolated application-level ACK component into the production M11 TCP role transport. This report covers the local V7 implementation commit, Windows and isolated validation, the openEuler Gate result package, and the claims boundary for the next review step.

本报告仅固化已验证的 V7 生产角色传输 ACK、跨平台证据和数据来源结论；它不构成 Stage 3、Freeze、Real Canary 或正式实验完成声明。

This stage does not enter Stage 3, does not create a Freeze Candidate, does not run Real Canary, and does not run the formal 10-task experiment.

## Identity

- V7 branch: `experiment/m11-openeuler-v7-production-ack`
- V7 commit: `497e5364c32afdc344a63054c281b4b72cf043fa`
- V7 tree: `34b8bf2ac6c6481e004c7c2d7fdc53dcf12563da`
- V6 baseline commit: `c1026468a6d7786789d94264ae5ea3e9fd388aa5`
- V6 baseline tree: `0f5e0220ac83ec4a4716bd174934e954b0608fe8`

## Production ACK integration

The production integration audit status is `integrated`.

Production importers:

- `runtime/tcp_agent_broker.py`
- `runtime/tcp_agent_worker.py`
- `runtime/end_to_end_process_runtime.py`

Evidence-only importers:

- `scripts/run_m11_openeuler_v6_evidence.py`
- `scripts/run_m11_openeuler_v7_evidence.py`

Test-only importers:

- `tests/m11/test_tcp_ack_evidence_verifier.py`
- `tests/m11/test_production_ack_integration.py`
- `tests/m11/test_end_to_end_tcp_agent_chain.py`

The production role chain uses `ApplicationAckSession` through `TcpAgentBroker` and `tcp_agent_worker_main`. ACK-required production data messages are `ACTION`, `STATE`, `MEMORY`, and `ERROR`. Control frames exempt from ACK are `ACK`, `HELLO`, `HELLO_ACK`, `CAPABILITY_REGISTRATION`, `REGISTRATION_ACK`, `SHUTDOWN`, `SHUTDOWN_ACK`, `RETRY`, and `RECONNECT`. ACK-of-ACK remains prohibited.

The production chain is synchronous with a single reader per connection. Pending ACK state is bounded by retry and timeout policy, and duplicate suppression is scoped to the live session/process lifetime.

## Processed dataset provenance

The processed dataset blocker was resolved before the V7 bundle and openEuler Gate. The accepted source type is `immutable_prior_gate_fixture`.

- Source bundle SHA256: `209589546226770569961744f1434b1b094ed4aa5db62e7a93e3923538a5bdbb`
- Source artifact: V6 openEuler Gate bundle
- Required task count: `20`
- Required task coverage: `complete`
- Required task IDs SHA256: `437e559162c8fa757593a8a155106ee9549235b8cf695f5750b0cfc7f94d47a1`
- MBPP processed dataset SHA256: `5b85ab9e689d49535ca832e8808c37baa28900bccf96d1f026d9a0b64adbceb3`
- HumanEval+ processed dataset SHA256: `fa7bae37effce46c686946fac94f75002742c0336eac0b9b02df7d13948e269b`
- MBPP record count: `427`
- HumanEval+ record count: `164`
- Dirty workspace use: cross-check only
- Synthetic substitute: rejected
- Offline materialization: verified locally and in an isolated Git worktree

## Local and isolated validation

Local validation before bundle creation:

- Original dataset-blocked nodes: `24 passed`
- `tests/m11`: `39 passed`
- Full suite: `172 passed`
- Materializer negative tests: `6 passed`
- Windows production normal ACK: `verified`
- Windows production retry: `verified`
- Windows production reconnect: `verified`
- Windows standalone ACK component: `verified`
- Production ACK integration audit: `integrated`

Isolated Git worktree validation:

- Isolated 24 nodes: `24 passed`
- Isolated `tests/m11`: `39 passed`
- Isolated full suite: `172 passed, 0 failed, 0 skipped`
- Isolated Windows production ACK evidence: `valid=true`
- Dirty workspace dependency: `false`

## Bundle and result package

V7 bundle:

- Path: `release/private/m11_openeuler_gate_bundle_v7_20260722.tar.gz`
- Size: `9906004`
- SHA256: `55b35ada5c1e57941d5a3128aa33ad72a0612409022091445a25102e8384bfbd`

V7 result package:

- Path: `release/private/m11_openeuler_gate_results_v7_20260722.tar.gz`
- Size: `40358`
- Remote SHA256: `94af96dd012e753e3eff13bd4d241bddaf7e58325d07a46bb988d93afe003059`
- Local SHA256: `94af96dd012e753e3eff13bd4d241bddaf7e58325d07a46bb988d93afe003059`
- Security scan: `valid=true`
- Isolated extraction: `runs/m11/stage2_5_openeuler_v7_import_20260722/result_extracted`
- Analysis: `runs/m11/stage2_5_openeuler_v7_import_20260722/v7_gate_analysis.json`

The result package contains structured `output/`, `evidence/`, `MANIFEST.json`, `SOURCE_COMMIT`, `SOURCE_TREE`, `CHECKSUMS.sha256`, `source_extra_files.json`, and V5 negative input evidence. It does not contain a source snapshot or `.git`.

## openEuler Gate V7 result

OpenEuler Gate V7 passed all required local analysis checks:

- Preflight: `true`
- Git context: `true`
- Processed dataset check: `true`
- Aggregate evidence: `valid=true`
- Result package security scan: `true`
- `tests/m11`: `39 passed in 17.20s`
- Full suite: `171 passed, 1 skipped in 87.48s (0:01:27)`
- Skip increased: `false`

Evidence statuses:

- Golden: `verified_gate_evidence`
- Unix Socket: `verified_gate_evidence`
- Agent: `verified_gate_evidence`
- StateVector: `verified_gate_evidence`
- Memory: `verified_gate_evidence`
- Sandbox: `verified_gate_evidence`
- standalone ACK component: `verified_gate_evidence`
- production Golden ACK: `verified_gate_evidence`
- production retry: `verified_gate_evidence`
- production reconnect: `verified_gate_evidence`

Production Golden ACK metrics:

- Runtime kind: `production_role_chain`
- Production transport module: `runtime.tcp_agent_broker/runtime.tcp_agent_worker`
- Role sequence: `Planner`, `Retriever`, `Solver`, `Executor`, `Critic`, `Solver`, `Executor`, `Summarizer`
- Unique role PID count: `5`
- Broker provider request count: `0`
- Logical data message count: `6`
- ACK-required message count: `12`
- ACK sent count: `12`
- ACK received count: `12`
- Missing ACK count: `0`
- Unexpected ACK count: `0`
- All required messages ACKed: `true`
- Data byte match ratio: `1.0`
- ACK byte match ratio: `1.0`
- Data wire bytes: `10862`
- ACK control wire bytes: `4698`
- Final answer hash: `0a230679abef203d1704fb7663af37bcf3d486f57f8e7d925a6cd1f3c3291fcb`

Production retry metrics:

- Status: `verified_gate_evidence`
- Retry trigger count: `1`
- Retry success count: `1`
- ACK-required message count: `12`
- ACK sent/received: `12 / 12`
- Missing ACK count: `0`
- Duplicate application dispatch count: `0`
- Data byte match ratio: `1.0`
- ACK byte match ratio: `1.0`

Production reconnect metrics:

- Status: `verified_gate_evidence`
- Reconnect trigger count: `1`
- Reconnect success count: `1`
- ACK-required message count: `12`
- ACK sent/received: `12 / 12`
- Missing ACK count: `0`
- Duplicate application dispatch count: `0`
- Data byte match ratio: `1.0`
- ACK byte match ratio: `1.0`

## SSH recovery note

The openEuler Gate completed before result download. The result download was delayed by intermittent host-to-guest SSH connectivity. Recovery stayed limited to host-side Hyper-V transport handling: redundant no-IP/no-switch VM adapter removal, confirmation that vRSS/VMMQ were disabled on the active VM network adapters, and VM network recovery. The Gate was not rerun. The result archive was reconstructed through short SSH/base64 chunks and accepted only after the local SHA256 matched the remote SHA256.

## Final V7 status

- `openeuler_v7_gate_passed=true`
- `production_ack_integrated=true`
- `processed_dataset_provenance_verified=true`
- `eligible_for_stage3_review=true`
- `ready_for_stage3_ingestion=false`
- `stage3_review_passed=false`
- `stage3_ingested=false`
- `m11_freeze_candidate_created=false`
- `eligible_for_real_canary_review=false`
- `real_canary_started=false`
- `real_canary_completed=false`
- `ten_task_experiment_started=false`
- `ten_task_experiment_completed=false`
- `pushed=false`
- `merged=false`
- `tag_created=false`

## Claims boundary

Allowed V7 claims:

- The V6 application ACK component is integrated into the M11 production TCP broker/worker role transport.
- Production Golden, retry, and reconnect ACK gates are verified on Windows and openEuler for the deterministic mock role chain.
- The openEuler V7 Gate result package matches the downloaded SHA256 and passes the local result security scan.
- Processed dataset provenance is verified from a SHA-verified prior Gate fixture, not from the dirty workspace.
- The V7 implementation is eligible for a new Stage 3 V3 review.

Prohibited claims:

- No Stage 3 review has passed.
- No Freeze Candidate has been created.
- No Real Canary has been started or completed.
- No formal 10-task experiment has been started or completed.
- No external real model inference is verified by this V7 Gate.
- The standalone ACK component is not a substitute for production role-chain ACK evidence.
- Retry/reconnect are not claimed to occur in every normal Golden execution.
- Duplicate suppression is not claimed to provide exactly-once delivery across process crash or machine restart.
