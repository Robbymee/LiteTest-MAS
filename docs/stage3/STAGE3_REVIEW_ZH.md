# M11 V8R3R4 Stage 3 审查

审查日期：2026-07-26

审查对象：`experiment/m11-v8r3-linux-ready-formal`

审查提交：`e23e1569135b8a47ad40674ce00f9d691c9b2c05`

审查树：`3ef54298d7197a9922de6985c50ff35394c857c7`

## 结论

M11 V8R3R4 通过 Stage 3 文档审查，具备 Freeze Candidate 评估资格。

该结论只基于既有 Windows 与 openEuler 24.03-LTS-SP3 正式证据，不重跑实验，不修改证据包、结果包或哈希。openEuler 侧拓扑为 runner/protocol/evaluator 在 openEuler 执行，模型推理使用 Windows-hosted remote provider；不得表述为 Linux 来宾本机加载模型。

审查状态：

- `stage3_review_passed=true`
- `eligible_for_freeze_candidate=true`
- `freeze_created=false`
- `real_canary_started=false`
- `ten_task_experiment_started=false`
- `push_merge_tag_status=none`

## 证据来源

Windows evidence：

- `runs/m11/stage2_5_v8r3r4_windows_formal_20260725/`
- `independent_verifier.json`: `valid=true`, `manifest_valid=true`, `security_valid=true`, `statevector_verified=true`, `memory_reuse_verified=true`, `text_protocol_semantic_inputs_equal=true`
- `security_audit.json`: `valid=true`, `issue_count=0`

openEuler evidence：

- `runs/m11/stage2_5_v8r3r4_openeuler_formal_20260725_import/stage2_5_v8r3r4_openeuler_formal_20260725/`
- `independent_verifier.json`: `valid=true`, `manifest_valid=true`, `security_valid=true`, `statevector_verified=true`, `memory_reuse_verified=true`, `text_protocol_semantic_inputs_equal=true`
- `security_audit.json`: `valid=true`, `issue_count=0`

Release artifacts：

- Bundle: `release/private/m11_openeuler_v8r3r4_bundle_20260725.tar.gz`
- Bundle size: `9011493`
- Bundle SHA256: `92f0a41675cbad77ae543d31a486cf3d97377163bdfcd1abf131470c55bb7961`
- Result archive: `release/private/m11_openeuler_v8r3r4_results_20260725.tar.gz`
- Result archive size: `239190`
- Result archive SHA256: `db097c5658e269d08387190d2a7608de68eb5d73905aacedfec07136996c81a7`

## 双平台复现

Windows 与 openEuler 均完成四组端到端运行：

- `T`: UTF-8 JSON Text，无 StateVector，无 Memory
- `P`: Canonical-CBOR Protocol，无 StateVector，无 Memory
- `PS`: Canonical-CBOR Protocol，加 StateVector
- `PSM`: Canonical-CBOR Protocol，加 StateVector 和 Memory

Windows 汇总：

| Group | bytes | receiver total | messages | success rate | state use | memory injected/reused |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| T | 229330 | 229330 | 56 | 0.2 | 0 | 0/0 |
| P | 215792 | 215792 | 56 | 0.2 | 0 | 0/0 |
| PS | 222358 | 222358 | 54 | 0.3 | 10 | 0/0 |
| PSM | 214295 | 214295 | 52 | 0.4 | 10 | 1/1 |

openEuler 汇总：

| Group | bytes | receiver total | messages | success rate | state use | memory injected/reused |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| T | 229220 | 229220 | 56 | 0.2 | 0 | 0/0 |
| P | 215750 | 215750 | 56 | 0.2 | 0 | 0/0 |
| PS | 222306 | 222306 | 54 | 0.3 | 10 | 0/0 |
| PSM | 223199 | 223199 | 54 | 0.3 | 10 | 1/1 |

两端 evidence 中 `text_protocol_semantic_inputs_equal=true`，说明 Text 与 Protocol 的逻辑输入语义一致。各组 sender total 与 receiver accounted total 相等，通信字节对账成立。

## Agent 与闭环证据

V8R3R4 使用 Planner、Retriever、Solver、Executor、Critic、Summarizer 链路。Executor 是工具角色；LLM-backed 角色以 worker/provider trace 记录实际请求，不由 broker 代替角色调用模型。

闭环规则为：Solver 首轮候选进入 Executor；若公共测试失败，Critic 接收失败摘要并驱动第二次 Solver；最多两次 Solver 尝试。Stage 3 审查不采信 summary 布尔值，而以 provider traces、task results、state lifecycle、transport receipts 和 independent verifier 的重建结果为准。

本轮四组 `repair_success_rate=0.0`，表示本次固定任务和模型输出中没有成功修复任务；这不是证据缺失。Critic 闭环的触发、限制和记录仍由原始 role trace 与 task result 保留。

## Text/Protocol 与通信口径

V8R3R4 采用 application-layer socket byte 口径：

- `actual_bytes_written` 为每个实际 socket write 返回值之和。
- 每个 frame 的 header 与 payload 只计一次。
- ACK、retry、reconnect 若发生实际 write，按独立 write 计入。
- receiver 只用于对账，不与 sender 相加。
- 该口径不包含 TCP/IP/Ethernet header，也不等同于 provider token。

Windows 中 P 相对 T 的 `actual_bytes_written` 为 `215792` 对 `229330`。openEuler 中 P 相对 T 为 `215750` 对 `229220`。本结果可声明固定运行下 Protocol 应用层写入字节低于 Text；不得外推为所有 Agent 系统或所有任务的固定节省比例。

## StateVector

`StateVectorV2` wire 长度保持 33 bytes。PS 与 PSM 两组在 Windows 与 openEuler 均记录 `state_solver_use_count=10`，且 `state_vector_bytes=660`。独立 verifier 返回 `statevector_verified=true`。

审查确认 StateVector 不只是单元测试或编码样例，而是进入正式角色链并在 Solver 阶段被使用。允许声明 StateVector 生命周期和使用可审计；不得声明 StateVector 单独导致总体质量提升。

## Memory

PSM 组记录真实 Memory 检索、注入和复用：

- Windows: `memory_query_count=10`, `memory_hit_count=4`, `memory_accept_count=1`, `memory_injected_count=1`, `memory_reuse_count=1`
- openEuler: `memory_query_count=10`, `memory_hit_count=2`, `memory_accept_count=1`, `memory_injected_count=1`, `memory_reuse_count=1`

两端 `PSM_memory_audit.json` 均显示注入发生在 `mbpp_sanitized:733`，来源任务为较早的 `mbpp_sanitized:223`，`future_task_blindness_valid=true`。独立 verifier 返回 `memory_reuse_verified=true`。

允许声明 Memory 有非零真实注入与复用；不得声明 Memory 单独或普遍提升质量。

## Manifest、SHA256 与安全审计

两端 `artifact_manifest.json` 存在，independent verifier 返回 `manifest_valid=true`。两端 `security_audit.json` 返回 `valid=true` 和 `issue_count=0`。

openEuler result archive SHA256 为 `db097c5658e269d08387190d2a7608de68eb5d73905aacedfec07136996c81a7`，大小为 `239190`。既有状态记录表明其 47 个 tar 成员通过路径和类型安全审计。

公开文档禁止包含候选代码全文、原始模型响应、私有测试、凭据、本地绝对路径和私有 traceback。

## Skip 与边界

本 Stage 3 审查没有创建 Freeze、Canary、正式十任务实验或 tag。`freeze_created=false`、`real_canary_started=false`、`ten_task_experiment_started=false` 保持不变。

单平台 `independent_verifier.json` 中的 `eligible_for_stage3_review=false` 与 `openeuler_v8r3_gate_passed=false` 是平台局部字段，不能覆盖 `docs/STATUS.md` 中的双平台聚合结论。最终聚合状态为 `openeuler_v8r3_gate_passed=true` 与 `eligible_for_stage3_review=true`。

## Markdown 整理

本次执行采用保守归档策略。经引用检查，未确认存在可安全移动且与最终 README、代码、复现文档、证据清单或报告索引完全无关的 Markdown 文件。

移动清单：无。

原因：保留历史正式报告、复现说明、协议说明、证据矩阵、M9/M10/M11 阶段报告和交付材料，避免破坏审计链。

## Stage 3 审查结论

M11 V8R3R4 满足 Stage 3 审查条件：

- Windows/openEuler 双平台正式证据存在。
- 两端 independent verifier 均 `valid=true`。
- 两端 security audit 均 `valid=true`。
- Text/Protocol 逻辑输入一致。
- sender/receiver byte accounting 对账成立。
- StateVector 在 Solver 中有非零真实使用。
- Memory 在 PSM 中有非零注入与复用。
- Result archive SHA256 与大小固定。

因此写入：

- `stage3_review_passed=true`
- `eligible_for_freeze_candidate=true`

仍保持：

- `freeze_created=false`
- `real_canary_started=false`
- `ten_task_experiment_started=false`
- `metadata_commit_created=false`
