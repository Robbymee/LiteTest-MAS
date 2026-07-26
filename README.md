# LiteTest-MAS

LiteTest-MAS 是一个面向多智能体协作基础设施的实验原型。项目研究的问题不是单次代码生成能力，而是多个角色在规划、检索、求解、执行、批评和总结之间协作时，结构化通信、非文本状态传递和共享记忆能否被稳定实现、计量并在 Linux 环境复现。

当前最终验收结果以 M11 V8R3R4 为准：Windows 正式运行和 openEuler 24.03-LTS-SP3 复现均已完成，独立 verifier 与安全审计均通过。openEuler 侧使用 Windows-hosted remote provider；它证明的是 openEuler runner、协议栈、证据打包和评测链路复现，不声明 Linux 来宾本机加载模型权重。

## 研究问题

赛题要求系统围绕低开销通信、非文本状态传递和共享记忆复用完成可运行原型。LiteTest-MAS 的 V8R3R4 正式验收对应以下问题：

- 多个 Agent 角色是否以独立 worker/provider trace 参与真实协作。
- Text 与 Canonical-CBOR Protocol 是否能在同任务、同模型、同随机设置下进行端到端对比。
- `actual_bytes_written` 是否按真实 socket write 口径统计，并能与 receiver 对账。
- 33-byte `StateVectorV2` 是否实际进入后续角色输入并被 Solver 使用。
- Memory 是否只从已完成公开任务产生，且在后续同 family 任务中发生真实注入和复用。
- Windows 结果是否能在 openEuler 24.03-LTS-SP3 runner 中用同一冻结输入复现。

## 系统架构

V8R3R4 使用以下角色链：

```text
Planner -> Retriever -> Solver -> Executor -> Critic -> Solver -> Executor -> Summarizer
```

- Planner 生成任务阶段和状态。
- Retriever 根据公开任务关系、StateVector 和 Memory policy 做检索。
- Solver 产生候选解，并在 Critic 反馈后最多修复一次。
- Executor 只运行公开、版本化的任务级测试，不读取隐藏或官方参考测试。
- Critic 只在首轮公共测试失败时参与闭环。
- Summarizer 将成功任务的脱敏策略写入 Memory。

Executor 是工具角色，不计为 LLM Agent。候选代码全文、原始模型响应、私有测试、凭据、本地绝对路径和私有 traceback 均不得进入公开证据。

## 通信与状态机制

V8R3R4 包含四组端到端运行：

| Group | Transport | StateVector | Memory |
| --- | --- | --- | --- |
| T | UTF-8 JSON Text | off | off |
| P | Canonical-CBOR Protocol | off | off |
| PS | Canonical-CBOR Protocol | on | off |
| PSM | Canonical-CBOR Protocol | on | on |

结构化消息包含 action、输入参数、结果引用、能力或引用 ID、父消息 ID 和语义 hash。Text 与 Protocol 使用同一逻辑 action object，接收端还原为相同逻辑对象后进入同一 prompt compiler。

`actual_bytes_written` 是应用层 socket write 返回值之和，包含本次实际 frame 的 header 与 payload 一次。ACK、retry、reconnect 若发生实际写入，按独立 write 计入；receiver 字节仅用于对账，不与 sender 重复相加。

`StateVectorV2` 保持 33-byte wire format。V8R3R4 记录 `created -> registered -> sent -> received -> resolved -> validated -> used_in_solver` 生命周期，PS 与 PSM 均有 Solver 使用事件。

Memory 只保存公开安全的结构化摘要，按 task family、seed、scope 和时间顺序隔离。后续任务只能检索较早成功任务的记录，禁止自身或未来任务泄漏。

## 正式实验

冻结任务为两组公开关联任务，共 10 个：

- 字符串族：`118, 16, 285, 565, 7`
- 数组/顺序统计族：`101, 119, 223, 597, 733`

冻结参数包括模型逻辑名 `local-llama31-8b-instruct`、temperature `0`、seed `42`、max tokens `256`、最多两次 Solver 尝试、公共测试版本、StateVector/Memory policy 和四组实验配置。所有任务只使用公开描述、签名和版本化公共 Executor 向量。

Windows evidence：

- `runs/m11/stage2_5_v8r3r4_windows_formal_20260725/`
- `independent_verifier.json`: `valid=true`
- `security_audit.json`: `valid=true`, `issue_count=0`

openEuler evidence：

- `runs/m11/stage2_5_v8r3r4_openeuler_formal_20260725_import/stage2_5_v8r3r4_openeuler_formal_20260725/`
- `independent_verifier.json`: `valid=true`
- `security_audit.json`: `valid=true`, `issue_count=0`

openEuler result archive：

- `release/private/m11_openeuler_v8r3r4_results_20260725.tar.gz`
- size: `239190`
- SHA256: `db097c5658e269d08387190d2a7608de68eb5d73905aacedfec07136996c81a7`

Linux bundle：

- `release/private/m11_openeuler_v8r3r4_bundle_20260725.tar.gz`
- size: `9011493`
- SHA256: `92f0a41675cbad77ae543d31a486cf3d97377163bdfcd1abf131470c55bb7961`

## 实际结果

Windows:

| Group | socket bytes | receiver total | messages | success rate | Solver state use | Memory injected/reused | latency s |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| T | 229330 | 229330 | 56 | 0.2 | 0 | 0/0 | 76.3815 |
| P | 215792 | 215792 | 56 | 0.2 | 0 | 0/0 | 71.0312 |
| PS | 222358 | 222358 | 54 | 0.3 | 10 | 0/0 | 73.8249 |
| PSM | 214295 | 214295 | 52 | 0.4 | 10 | 1/1 | 69.6812 |

openEuler:

| Group | socket bytes | receiver total | messages | success rate | Solver state use | Memory injected/reused | latency s |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| T | 229220 | 229220 | 56 | 0.2 | 0 | 0/0 | 77.5976 |
| P | 215750 | 215750 | 56 | 0.2 | 0 | 0/0 | 72.1106 |
| PS | 222306 | 222306 | 54 | 0.3 | 10 | 0/0 | 74.9019 |
| PSM | 223199 | 223199 | 54 | 0.3 | 10 | 1/1 | 74.3709 |

两端均满足：

- Text/Protocol 逻辑语义输入一致。
- sender/receiver application-layer bytes 对账成立。
- StateVector 在 Solver 中被使用。
- PSM 中 Memory 注入和复用非零。
- manifest 与安全审计通过。

本结果只描述固定任务、固定模型、固定参数和本次运行拓扑下的观察值。Protocol 在固定运行中降低了 P 相对 T 的应用层 socket bytes，但不外推为所有 Agent 系统的固定节省比例。

## 复现与校验

默认校验不重跑模型：

```bash
python scripts/verify_m11_v8r3_formal.py runs/m11/stage2_5_v8r3r4_windows_formal_20260725
python scripts/verify_m11_v8r3_formal.py runs/m11/stage2_5_v8r3r4_openeuler_formal_20260725_import/stage2_5_v8r3r4_openeuler_formal_20260725
```

openEuler bundle 结构校验：

```bash
python scripts/verify_m11_v8r3_openeuler_bundle.py release/private/m11_openeuler_v8r3r4_bundle_20260725.tar.gz
```

结果包哈希校验：

```bash
sha256sum release/private/m11_openeuler_v8r3r4_results_20260725.tar.gz
```

Windows PowerShell 可用：

```powershell
Get-FileHash release\private\m11_openeuler_v8r3r4_results_20260725.tar.gz -Algorithm SHA256
```

## 证据索引

- Freeze: `experiments/m11/m11_v8r3_freeze.json`
- Runner: `scripts/run_m11_v8r3_formal.py`
- Verifier: `scripts/verify_m11_v8r3_formal.py`
- Windows report: `runs/m11/stage2_5_v8r3r4_windows_formal_20260725/PUBLIC_REPORT.json`
- openEuler report: `runs/m11/stage2_5_v8r3r4_openeuler_formal_20260725_import/stage2_5_v8r3r4_openeuler_formal_20260725/PUBLIC_REPORT.json`
- Windows verifier: `runs/m11/stage2_5_v8r3r4_windows_formal_20260725/independent_verifier.json`
- openEuler verifier: `runs/m11/stage2_5_v8r3r4_openeuler_formal_20260725_import/stage2_5_v8r3r4_openeuler_formal_20260725/independent_verifier.json`
- Stage 3 review: `docs/stage3/STAGE3_REVIEW_ZH.md`
- Stage 3 status: `docs/stage3/stage3_status.json`

## 已知限制

- openEuler 复现使用 Windows-hosted remote provider，不是 Linux 本机模型加载。
- V8R3R4 的质量结果仅限 10 个公开冻结任务。
- Memory 注入和复用为非零证据，但不单独证明 Memory 对质量提升具有普遍因果作用。
- StateVector 被 Solver 使用并可审计，但不声明它单独提高总体成功率。
- `actual_bytes_written` 是应用层 socket 口径，不包含 TCP/IP/Ethernet header。
- 未创建 Freeze、Canary、正式十任务实验或 tag。

## 项目目录

```text
agents/        多角色逻辑组件
protocol/      Text、Protocol、Canonical-CBOR 和传输收据
runtime/       worker、prompt compiler 和端到端运行时
state/         StateVector V2
memory/        Gated Shared Memory
experiments/   冻结配置和实验入口
scripts/       runner、verifier、审计和复现脚本
runs/          Windows/openEuler evidence
reports/       历史报告和阶段报告
release/       bundle、result archive 和发布材料
docs/          设计、状态、Stage 3 审查和复现文档
```

## 状态

`openeuler_v8r3_gate_passed=true`，`eligible_for_stage3_review=true`，`stage3_review_passed=true`。当前具备 Freeze Candidate 评估资格，但仍保持 `freeze_created=false`、`real_canary_started=false`、`ten_task_experiment_started=false`。
