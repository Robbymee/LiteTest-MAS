# Decisions

## 2026-07-26 M11 V8R3R4 cross-platform acceptance

R3R4 replaces R3R3 as the accepted V8R3 dual-platform result. It uses the same frozen tasks, public Executor tests, model settings, runtime, transport, StateVector, and Memory policy as R3R3; the sole evidence-infrastructure correction is CRLF-to-LF normalization when hashing UTF-8 frozen inputs. Both Windows and openEuler raw verifiers returned `valid=true`; their normalized input manifests match, and the downloaded openEuler archive passed an independent Windows verifier and a safe-tar audit. Therefore `openeuler_v8r3_gate_passed=true` and `eligible_for_stage3_review=true` are justified. This does not start Stage 3 or claim native openEuler inference: the provider remains Windows-hosted and remote.

## 2026-07-25 M11 V8R3R3 cross-platform input-hash boundary

The R3R3 Windows and openEuler runs each passed their raw-artifact verifier, and the downloaded openEuler archive passed an independent Windows verification using the exact Git context bundled for Linux. Cross-platform promotion remains blocked: five UTF-8 input files had different raw-byte SHA256 values because the Windows checkout used CRLF while the Linux bundle used LF. This is an evidence-manifest portability defect, not a task, protocol, StateVector, Memory, or security failure. R3R3 remains preserved as diagnostic evidence and cannot set `openeuler_v8r3_gate_passed` or `eligible_for_stage3_review`.

R3R4 normalizes CRLF to LF only when calculating frozen UTF-8 input hashes; binary inputs remain byte-hashed. It preserves the V8R3 task order, model settings, public tests, runtime logic, transport, StateVector format, and Memory policy. A fresh Windows/openEuler pair is required before any cross-platform status can change.

## 2026-07-25 M11 V8R3R2 evidence-integrity boundary

V8R3R2 replaces neither V8R2 nor the earlier V8R3 diagnostic directories.  It is the first V8R3 Windows result eligible for the subsequent Linux reproduction gate.  The failed `stage2_5_v8r3r1_windows_formal_20260725` run is retained because its T/P Critic logical inputs differed only in an executor-specific failure classification (`timeout` versus public assertion failure).  That classification must remain Executor-only public evidence: it is not a model input and must not make transport encoding a confound.

V8R3R2 charges `protocol_total_bytes` only as the sum of sender `actual_bytes_written` values for unique socket writes.  Every `recv()` now emits a distinct receive receipt; receiver totals are compared to, but never added to, sender totals.  The independent verifier rejects missing read/write receipts, unequal aggregate sender/receiver totals, an incorrect charged total, or a missing no-double-count declaration.  `PUBLIC_REPORT.json` and `security_audit.json` are written before the raw-artifact manifest is generated, so both are integrity-bound by it; the later independent-verifier output is intentionally outside the signed raw-evidence manifest.

The 2026-07-25 Windows V8R3R2 run passed raw-artifact verification but is not an openEuler result.  It may support only fixed-task Windows observations.  `openeuler_v8r3_gate_passed` and `eligible_for_stage3_review` stay false until the same frozen inputs and implementation are executed and independently verified on openEuler 24.03-LTS-SP3 with the provider topology explicitly recorded as Windows-hosted remote inference.

## 2026-07-25 M11 V8R3R2 offline Linux bundle boundary

The V8R3R2 Linux bundle is `m11_openeuler_v8r3r2_bundle_20260725.tar.gz`, SHA256 `3b652584a3091d92c6055e834646f097b437f803d882730bb1b5e6b218a844f5`, source commit `734e9868d3e1c2abd46c9ff7924e67731fc07f56`, tree `a59c492331a61546b2d1aa7fac3dba0d0b6b50e6`.  It uses an explicit, existing V7-verified `manylinux_2_17_x86_64` CPython 3.11 wheelhouse, not a network download or inferred dependency set.  Its exact lock is only `cbor2==5.6.5` and `pytest==9.0.3`; the bundled closure includes seven wheels and every wheel is checked as a complete ZIP with readable `METADATA` before packaging.

The bundle script refuses an absent remote-provider endpoint, a non-3.11/non-x86_64 target, a pre-existing output directory, and any online pip resolution.  The structural verifier confirms all archive paths/checksums and the required V8R3 runner/verifier entrypoints but does not claim a Linux execution.  Consequently this bundle makes the openEuler reproduction executable without changing platform state; it does not set `openeuler_v8r3_gate_passed`, `eligible_for_stage3_review`, or any lifecycle flag.

## 2026-07-25 M11 openEuler SSH recovery boundary

The original openEuler VM had no SSH listener on either private network while still reporting a healthy Hyper-V heartbeat.  After explicit user authorization to modify its guest network and `sshd`, one Hyper-V stop/start restored the pre-existing HostOnly endpoint `192.168.77.2/24` on MAC `00:15:5D:02:56:04`; `sshd` is active and BatchMode key authentication succeeds.  No offline VHDX mount, VHDX edit, bundle transfer, dependency installation, Gate execution, or experiment result occurred during this recovery.  The restored connection is operational infrastructure only, not openEuler V8R3 evidence.

## 2026-07-25 M11 V8R2 formal Windows evidence boundary

113. The 2026-07-25 V8R2 formal Windows run is a new public-evidence run, not a replacement for the 2026-07-24 preliminary values.  All four ablations use Canonical-CBOR at runtime; Text and Protocol costs are measured only by replaying the exact Full logical-message sequence and requiring equal logical payload hashes.

114. Public Executor vectors are hand-authored from public descriptions/signatures and are excluded from all agent prompts.  Formal evidence persists only public test metadata and hashes, never candidate source, raw provider text, hidden/official tests, paths, credentials, or traceback.  A natural repair occurred in the formal task sequence; consequently no artificial repair diagnostic contributes to any formal metric.

115. A formal run is invalid if concurrent runners can write the same output directory.  The interrupted concurrent directories are retained as invalid diagnostics and excluded from all summaries.  A later run must first confirm that no earlier runner PID remains active.  Only `stage2_5_v8r2_windows_formal_20260725` is the valid Windows evidence directory for this milestone.

## 2026-07-24 M11 V8R2 real-agent, byte-accounting, and Memory boundary

110. V8R2 defines `protocol_total_bytes` as the sum of one `actual_bytes_written` value for every actual socket write.  A frame header and payload are included by that single write; ACK, retry, reconnect, and receiver-byte fields are audit and reconciliation data, not additional charges.  The broker/worker ACK path now supports an explicit canonical-CBOR action payload codec instead of treating CBOR as UTF-8 JSON.

111. V8R2's real-agent criterion is process-local provider invocation: Planner, Solver, and Critic must each have a request trace containing worker ID, PID, request ID, input/state/prompt hashes, output/state-update hashes, logical endpoint, and token usage when supplied by the provider.  The broker routes TCP frames only and makes no provider call.  The public repair fixture is allowed solely to establish a visible Executor-failure -> Critic -> Solver-repair loop; it uses only a public Python syntax/interface check and never accesses official, hidden, or reference tests.

112. `MemoryV2Record` is extended and V8R2 freezes `m11_v8r2_memory_policy.json` before execution.  Required public fields are algorithm family, edge-case tags, applicability conditions, reusable strategy, source task metadata, and provenance.  Scope isolation, writer future-task blindness, public-content filtering, failed-record rejection, and the fixed confidence/relevance/top-k/token thresholds are mandatory.  A Windows pass is evidence only: it cannot set `openeuler_v8r2_gate_passed` or `eligible_for_stage3_review`.

## 2026-07-22 M11 V7 openEuler Gate status boundary

107. V7 production ACK integration is accepted for the next Stage 3 review only after the openEuler Gate result package SHA256 `94af96dd012e753e3eff13bd4d241bddaf7e58325d07a46bb988d93afe003059` matched locally and remotely, the result package security scan returned `valid=true`, and the extracted evidence reported production Golden, retry, reconnect, standalone ACK component, Golden, Unix Socket, Agent, StateVector, Memory, Sandbox, `tests/m11`, and full suite success. This establishes `openeuler_v7_gate_passed=true`, `production_ack_integrated=true`, `processed_dataset_provenance_verified=true`, and `eligible_for_stage3_review=true`; it does not establish Stage 3 ingestion, Freeze Candidate creation, Real Canary, or a formal 10-task experiment.

108. V7 processed dataset provenance is fixed to the SHA-verified V6 openEuler Gate bundle as `source_type=immutable_prior_gate_fixture`. Dirty workspace processed files may only be used as cross-checks, synthetic substitutes are rejected, and future V7 bundle or Stage 3 review must preserve the offline materialization and verification path. The accepted processed file hashes are MBPP `5b85ab9e689d49535ca832e8808c37baa28900bccf96d1f026d9a0b64adbceb3` and HumanEval+ `fa7bae37effce46c686946fac94f75002742c0336eac0b9b02df7d13948e269b`.

109. The intermittent openEuler SSH outage during V7 result retrieval is treated as host-side transport instability only. Recovery may refresh Hyper-V host-side networking and remove redundant no-IP/no-switch adapters, but must not change openEuler package sources, DNS, certificates, experiment configuration, task selection, thresholds, model configuration, or result content. The V7 Gate must not be rerun solely because the download path failed; result retrieval must instead preserve and verify the existing remote result archive by SHA256.

## 2026-07-22 M11 V7 processed dataset provenance and production ACK boundary

M11 V7 processed datasets are sourced from the SHA-verified V6 openEuler gate bundle, not from the current dirty workspace and not from synthetic fixtures. The materializer accepts only provenance-manifest whitelisted members and rejects bundle/member SHA mismatches, path traversal, symlink/hardlink/device/FIFO entries, missing required tasks, duplicate task IDs, schema mismatches, `synthetic_substitute`, and `untracked_local_only`. V7 bundle build may use an explicitly supplied V6 bundle to materialize dataset files into staging, but the final V7 bundle must not include the V6 source bundle itself; openEuler preflight verifies the embedded processed dataset hashes, schema, and required task coverage.

V7 may claim only that production ACK is integrated into the broker/worker TCP path and verified by local Windows production normal/retry/reconnect gates until the openEuler V7 Gate is actually run and passes. It must not claim Stage 3, Freeze, Real Canary, formal experiment completion, or openEuler success before those steps execute.

## 2026-07-21 — M11 V6 requires explicit application-layer ACK evidence

Stage 3 re-audit of V5 found that TCP kernel ACKs and control-frame booleans are insufficient evidence for M11's application-layer ACK claim. V6 therefore defines `ack_count == ack_received_count` and requires explicit `MessageType.ACK` frames for ACK-required data messages, plus structured counters for required/sent/received/missing ACKs, ACK timeout retry, reconnect resend, duplicate delivery handling, and separate data/ACK byte matching. The verifier must reject V5-style `ack_count=0` evidence even when `status=verified_gate_evidence`.

This decision is infrastructure-only. It does not change M11 task selection, model behavior, StateVector semantics, Memory policy, Sandbox policy, evaluation thresholds, or any M9/M9.1/M10 freeze.

## 2026-07-19 M10 MBPP 三 seed 预正式实验

90. M10 MBPP 三 seed 预正式实验必须在本地 checkpoint freeze 上运行。首次 freeze `177853f55291a1e316b921d56f0e9d1fa3f279d2` 的 120 条运行发现 `duplicate_registration_bytes` 口径将“被 dedup 避免发送的字节”误标为“实际重复发送的 wire bytes”，因此该运行目录 `runs/m10/mbpp_preformal_3seed_20260719/` 作废，仅保留诊断。修正后创建新 freeze `72bb166e901b129875384413df0e43c53c6daafc`，source tree hash `2a60185129613572c6f6cc541697844a666b64e6`，并从头重跑三 seed，最终有效目录为 `runs/m10/mbpp_preformal_3seed_20260719_v2/`。

91. M10 预正式结果显示 C3 是通信层主方案：MBPP seeds 42/43/44 上 C3 wire saving 均为 `66.28%`，pooled saving 为 `66.28%`，break-even round 为 `1`，Provider Prompt Token 与 C1 相同。C4 是 Safe Compiler、Memory routing 和 sparse routing 的端到端消融：pooled wire saving 为 `66.60%`，质量与 C1/C3 相同，但 Provider Prompt Token 不低于 C1，因此不得声称 C4 在本轮预正式实验中实现 Prompt Token 节省。

92. MBPP 三 seed 预正式质量比较按 C2_vs_C1、C3_vs_C1、C4_vs_C1、C4_vs_C3 分别输出。四项 observed success delta 均为 `0.0`，paired bootstrap 与 task_id cluster bootstrap 95% CI 均为 `[0.0, 0.0]`，状态为 `true`。该判断只适用于 MBPP 三 seed 预正式范围；未运行 HumanEval+ 前不得声明完整 M10 正式结论。满足预正式进入 240 条正式实验的工程条件不等于正式实验已经完成。

## 2026-07-19 M10 C4 Safe Compiler 质量边界

88. M10 C4 的 Prompt 压缩不得删除或概括 task-specific semantics：function name、完整 signature、完整公开 description、公开约束和返回 code only 指令必须保留。新增 `prompt_semantic_coverage` 审计作为真实后端记录的必备字段；任一 required task field 缺失、coverage < 1.0、description hash 不一致、Memory 冲突、控制字段泄漏或 Prompt 结构异常时，必须 fallback 到 Safe Compact Prompt。Memory 只能附加在完整任务语义之后；冲突或超预算时删除 Memory，不裁剪任务。

89. 2026-07-19 对 C4 独有失败任务 `mbpp_sanitized:794` 的 A-H 反事实消融表明，失败来自 Sparse Routing 过早停止注入有效公开 Memory：无 Memory 的 B/C/G 均失败，带 Memory 的 A/D/E/F/H 均通过。C4 因此改为每轮对通过 Gate、无冲突且在预算内的公开 Memory 进行安全附加；通信层继续使用 receiver-known cache 和 session-local 短 ID，本地 resolve/cache lookup 不计入 wire bytes。修复后 C4 在 MBPP seed 42 10 轮 canary 中恢复到 `9/10` task success 和 `28/31` official tests，但 Provider Prompt Token 回到 `1444`，不再保留修复前约 12% 的 Prompt Token 节省。该结果要求报告将 C3 作为通信层主结果，将 C4 作为端到端优化/消融结果，且不得声明正式 M10 质量非劣。

## M10 CompactProtocol V3

83. 2026-07-18 在 Windows 本地 `llama-server` 上完成 M10 bounded real-backend canary：MBPP、seed 42、C1-C4 各 2 轮，共 8 条请求。真实服务调用、Llama tokenizer、semantic hash 校验和公开字段审计均通过，`semantic_hash_match_rate=1.0`、`infrastructure_failure_count=0`。该结果范围固定为 `m10_real_backend_canary`，不升级为正式 M10 结论；wire-byte 节省率和 task success 必须等待完整预注册运行后再解释。
84. M10 正式真实后端模式必须加载 `M10_TOKENIZER_PATH`，不得在 Token 指标为 `unavailable` 时继续执行真实 canary 或正式运行。mock canary 可保留 Token 与 Provider 指标为 `unavailable`。M10-A 只解释相同 canonical semantics 下的通信编码成本，M10-B 才解释 Text baseline 对比 V3 + Prompt Compiler + Novelty Gate + Sparse Routing 的 Provider Token、时延和质量；两类结论不得混写。
85. 2026-07-18 的 M10 单 seed 十轮真实序列 canary 只覆盖 MBPP、seed 42、C1-C4 各 10 轮，共 40 条请求，不是 240 条正式实验。结果显示 C3 额外 wire bytes 主要来自对三个 receiver 的重复 registration，而非 binary action frame 本身；C2 的 V2 JSON prompt 导致 provider prompt token 上升和质量下降。该 canary 可用于修正协议计量与报告，不得作为正式节省率或质量非劣结论。
86. M10 V3 registry 修复后，registration 采用 dataset + seed + experiment group 级 sequence 共享 registry；capability/schema/template 每个 sequence 只握手一次，task、memory 和公共参数按 canonical hash 全局去重，receiver 仅接收短 ID 引用。Memory group reset 只重置 Memory 注入范围，不重置 Protocol Session。本地 resolve 不计入 wire bytes，unknown reference 必须为 0。
87. M10 质量非劣统计改为逐比较项输出，不再使用全局 `quality_noninferior`。比较项固定为 C2_vs_C1、C3_vs_C1、C4_vs_C1 和 C4_vs_C3；当 paired task 数不足 30 且观察结果未失败时，状态为 `insufficient_sample`，不得因 10 个任务成功率相同而标记 true。2026-07-18 v2 canary 中 C4_vs_C1 和 C4_vs_C3 为 `false`，因此不得启动 120 条预正式实验。

81. M10 作为独立实验使用 `experiments/m10_*`、`runs/m10/` 和 `reports/m10/`，不复用或重写 M9/M9.1 的正式记录、Spec、聚合产物、Bootstrap、Dashboard 或 freeze。C1-C4 共享 canonical semantic object，Protocol 解码后必须通过 semantic hash 校验。
82. V3 将握手、能力和注册放入 control plane，将短 ID Action Frame、State Delta 和必要变化字段放入 data plane；Executor 只接收 Prompt Compiler 生成的最小语义，不接收原始协议 JSON。缺少本地 Llama 3.1-8B tokenizer 时，Token 指标必须写 `unavailable`，禁止使用 `split()` 伪装真实 Token。

## 最终提交前一致性修复

79. 当前主分支在执行边界解析 CompactProtocol V2 的 StateVector 和 Memory 引用：协议层保留 ID 传输，Executor 严格 decode 33-byte StateVector，并仅解析当前隔离 scope 内已经通过门控的公开 Memory 摘要。此修复不修改 M9/M9.1 冻结记录，也不倒写历史实验行为。
80. 当前新记录的 `memory_injected_bytes` 只统计真正写入执行上下文的 Memory JSON；`memory_injected_tokens` 使用 `whitespace_v1` 估算。该估算不与 Provider `prompt_tokens` 作同口径比较。

## 88. 演示 PPT 与视频可由公开结果生成，参赛承诺书必须由真实主体签署

演示材料使用独立 `requirements-presentation.txt` 和 `build_competition_presentation.py` 生成。PPTX 保持可编辑，视频由相同公开内容生成并通过真实解码与像素检查；openEuler 测试只用标准库检查 Open XML、MP4 容器签名、体积和禁止字段，不要求安装演示构建依赖。视频是无声演示，文档必须如实标注。

参赛承诺书涉及参赛主体身份和法律承诺，自动化流程不得代签、虚构主体或生成假完成材料。严格审计在真实承诺书到位前继续失败，`v1.1.0-competition` 仍不得创建。

## 87. 全部 tracked Markdown 必须中文化，历史主目录路径以中性占位符脱敏

交付审计的 Markdown 规则已提升为零缺口：全部 tracked Markdown 必须为 UTF-8 且含中文正文，测试固定断言 `markdown_failure_count == 0`。对 `docs/STATUS.md` 中已不适合公开的历史 openEuler 主目录，以 `<openEuler 工作目录>/` 中性前缀替换；不修改日志文件名、SHA、实验数值、冻结关系或结论。

Markdown 合规不等于最终赛事交付完成。严格审计在真实承诺书、PPT、视频或下载说明到位前继续失败；不得通过占位内容或放宽审计规则取得 `valid=true`，也不得创建 `v1.1.0-competition`。

## 86. 中文核心文档可以补齐，真实赛事材料不得用占位内容替代

总流程要求的中文设计、部署、复现、统计、演示和技术报告文档已从现有公开代码、冻结 Spec 与公开聚合中补齐；报告文件名修正不改变 M9 任何数值或内容。文档测试固定检查所需 20 份中文文件存在、严格 UTF-8 解码且一级标题含中文。

本阶段不创建虚构的参赛承诺书、演示 PPT、视频或下载链接。剩余英文历史文档和真实赛事材料必须在后续独立阶段处理；严格交付审计在全部缺口消除前仍必须保持失败，`v1.1.0-competition` 继续禁止创建。

## 85. 中文文档与赛事交付物必须先经独立审计，再进入补齐阶段

新增 `audit_competition_delivery.py` 作为标准库审计器。严格模式将 Markdown 或交付物缺口作为失败返回；`--allow-incomplete` 只用于在交付尚不完整时生成可复核报告，不得将 `valid=false` 解释为验收通过。审计范围包括 Git 跟踪 Markdown 的 UTF-8、中文正文、围栏、相对链接、个人绝对路径和凭据形态，及指定中文文档、根目录交付类别和受保护 M9/M9.1 freeze、发布标签。

截至本次审计，中文文档体系和根目录赛事材料尚未完整，不得创建 `v1.1.0-competition` 或宣称赛事交付验收完成。后续必须在独立阶段逐项补齐文档与真实交付材料，并重新执行严格审计；不得以空白占位文件伪造承诺书、PPT、视频或视频下载说明。

## 84. 赛事 Dashboard 离线产物采用显式 UTF-8 LF 字节写入

赛事 Dashboard 继续保留 `build_data()` 的公开双实验数据契约，并在同一输出目录生成独立、无需网络请求的 `index.html`。由于 `Path.write_text()` 会按平台执行文本换行转换，Windows 与 openEuler 曾在语义一致的情况下产生不同文件 SHA。构建器因此固定使用 UTF-8 编码后的字节写入，并以 `\n` 作为唯一换行符，使公开离线交付物可跨平台逐字节复现。

页面将 M9/M9.1 的概览、数据集、任务组与 Seed 聚合视图隔离展示，不从不同粒度的聚合行推导交叉结果。前端仅用 `createElement`、`textContent` 和属性赋值渲染公开数据；嵌入 JSON 会转义 HTML 上下文敏感字符。构建前继续拒绝禁止字段、凭据和绝对路径值。该决定不改变正式实验记录、冻结提交或统计结论。

82. 赛事 Dashboard 使用独立公开数据构建器，不修改冻结 M10 Dashboard 语义。输入限定为 `reports/m9/` 的公开 CSV/manifest 与 `reports/m9_1/` 的公开 JSON；输出采用字段白名单并递归拒绝候选代码、私有测试、原始响应、凭据和请求 ID，缺失指标继续保留为 `unavailable`。

83. 赛事 Dashboard 的离线 `index.html` 将公开数据嵌入 `application/json` 节点，数据序列化时转义 `&`、`<`、`>`，页面动态渲染只使用 `createElement`、`textContent` 与属性赋值。M9 的 dataset/task-group/seed 和 M9.1 的同类聚合分别显示，不交叉推导；M9 缺失的 Spec hash 显示为 `unavailable`。

79. M9.1 P9.18 的有效计量只使用 freeze `c79fd4826627bf61faf5d90540a014d243a59edd`、Spec SHA `3ad520c75bb66e8a4617daa64d6824183cbeaa5a1e1cb01dcd50035f145231f6` 和 Strict Verifier 通过的 240 条 `public/tasks` final records。公开聚合归档在 Windows 回传后必须同时匹配远端归档 SHA-256 `24bc21fca5517e69d3d3610872c7d1c7d2fd974a7cd0115de1ad5e77a8e07aa9` 与聚合 SHA `7745118aa03152d7e1656fd3765acba2ed451303f9a6ad184fc1eb0c26194ab0`；不得使用旧 `87c4461` 的无效正式结果生成结论。
80. M9.1 公开报告中，S2 相对 S1 的同单位 Agent 通信 Token/字符比较、握手摊销、重复上下文、task-cluster Bootstrap 和 Memory effective reuse 等未由公开记录可靠恢复的字段必须标记为 `unavailable`。不得将不同单位的 Text 字符与 Protocol bytes 直接比较，不得把 Memory 引用后的可评测结果解释为因果质量提升。

81. 为恢复 Windows 到 openEuler 的稳定公开产物传输，断开了 `openEuler-24.03-LTS-SP3` 上无 IP 的冗余 `OA-HostOnly` 虚拟网卡，保留承载 `192.168.77.2` 的 `OA HostOnly Adapter`；同时恢复 HostOnly 适配器的 RSC、LSO、RSS 禁用设置。该调整只作用于主机—来宾传输稳定性，不修改模型、任务、Spec、冻结 worktree 或正式实验结果。公开归档在 1 KB 传输块重建后必须匹配远端 SHA-256，Git bundle 同步必须匹配本地 SHA 并以 `merge --ff-only` 完成。

1. Use a lightweight in-house system; do not heavily fork AutoCodeAI.
2. Use AutoCodeAI only as a reference for Agent, sandbox, and memory modules.
3. MBPP-Sanitized is the primary experiment dataset.
4. HumanEval is the external-validation dataset.
5. Hand-authored tasks such as A01 are smoke tests only.
6. Preserve mock/template Agents at the current stage.
7. The first SharedMemory implementation is planned to use SQLite.
8. The first StateVector may use a deterministic hash vector.
9. Replace that vector with real embeddings only in a later stage.
10. Reproduce all formal results on openEuler.
11. Do not copy a Windows `.venv` to openEuler.
12. Reinstall dependencies on openEuler.
13. M2.0 imports only user-provided local MBPP-Sanitized files; it never downloads data or changes network/certificate configuration.
14. The M2.0 importer stores official tests separately and constructs agent-visible context from an explicit allowlist.
15. With explicit authorization on 2026-07-11, MBPP-Sanitized is sourced from Google Research and HumanEval+ v0.1.10 from EvalPlus; raw releases remain local and Git-ignored.
16. Candidate manifests contain only static agent-visible metadata. Deterministic recommendations are not final experiment selections and require human confirmation.
17. The automatic `list` and `empty_input` recommendations were rejected: risk-tag co-occurrence does not establish a continuous-task relationship.
18. The fixed, human-approved primary MBPP sequences are `mbpp_list_rearrangement` (591, 644, 586, 743, 632) and `mbpp_regex_string_matching` (434, 285, 787, 794, 607), in the recorded order.
19. Selection requires semantic relatedness, reusable testing knowledge, non-duplicative tasks, and coverage of distinct task types. The selection manifest never exposes hidden tests and must not be changed in response to experiment outcomes.
20. M2.2 runs the two approved groups as isolated sequences of five rounds each, for ten rounds per mode. Manifest order is authoritative; Text and Protocol share the task plan but do not share Agent instances, messages, or state.
21. M2.2 has no cross-task long-term memory or StateVector. Hidden tests remain outside agent views and all `runs/` artifacts remain untracked.
22. `task_plan_sha256` hashes the mode-independent task plan; `deterministic_result_sha256` hashes only safe logical round results and excludes timestamps, absolute paths, and machine-specific fields. M2.2 is a runner-completeness stage, not formal metric comparison.
23. M2.3 uses HumanEval+ v0.1.10 as the external-validation source. Its canonical solution remains local `code_under_test` only; agent-visible context excludes reference implementations, official tests, contracts, and inputs.
24. M3 Evaluator is independent and read-only. It reports `mock_validation` only, uses white-listed output fields, and distinguishes unavailable metrics from zero.
25. Deterministic evaluation paths are repository-relative POSIX strings; absolute paths, usernames, hostnames, timestamps, and output directories do not affect input or deterministic evaluation hashes.
26. M4 defines a model-independent synchronous Backend interface with deterministic Mock and OpenAI-compatible implementations. Unknown backends never silently fall back to Mock; provider usage absent from a response remains unavailable.
27. OpenAI-compatible configuration is environment-driven, defaults to SSL verification, uses bounded retry categories, and redacts API keys. M4 performs dry-run validation only; M5 is required for any real request and openEuler must not host a large local model.
28. M5 serves the Windows-local Llama 3.1 8B Instruct Safetensors snapshot through a lightweight Transformers/FastAPI OpenAI-compatible service. Snapshot resolution is supplied at runtime; no snapshot hash or Windows absolute path is committed. The service uses local files only, non-streaming generation, inference mode, and a single generation lock.
29. openEuler invokes the Windows service only over the firewall-restricted HTTP address `172.24.64.1:8000`; it never loads the model, uses Ollama, or calls a remote model API. Requests use `temperature=0`, seed `42`, timeout 300 seconds, at most one retry, and concurrency one.
30. M5 records only white-listed task identity, request, usage, latency, status, and error metadata. Prompt construction is from the approved `agent_visible_context` allowlist and rejects hidden tests, canonical/reference solutions, official tests, contracts, credentials, and authorization fields.
31. M5 results are `real_llm_pilot` with conclusion scope `integration_and_runtime_validation_only`. The successful 2-task pilot and fixed 10-round validation establish service/backend integration only; they are not M9 formal ablation or model-quality conclusions.
32. M6 uses a deterministic in-memory FIFO SharedMemory rather than an external service. Each instance is constructed for one dataset/group/seed scope, defaults to 32 records and 8192 serialized bytes, rejects prohibited fields before persistence, and is reset/closed at group boundaries. These limits are frozen before M9.
33. M7 StateVector is a compact, explicitly enumerated JSON state record capped at 512 bytes. It carries lifecycle metadata and safe memory IDs only, never arbitrary prompt text, hidden evaluation material, answers, credentials, or paths.
34. M8 evaluates candidate code only in a temporary-directory child process with `shell=False` and Python isolation. It returns counts and error categories only; it never writes private test source or assertion values into prompts, StateVector, SharedMemory, public traces, or reports.
35. M9 Readiness freezes `candidate_codegen_v1` and `candidate_parser_v1`. The prompt is built solely from agent-visible task fields; private tests enter only after candidate generation in the ignored private Sandbox workspace. The 10-task readiness preflight is not part of formal M9.
36. The pre-`7e74d29` readiness outputs are retained but invalidated because the private adapter did not reliably load candidates under `python -I` and did not invoke HumanEval's private check. Readiness v2 is the only valid gate result for M9.
37. M9 strict verification derives expected work exclusively from a validated Spec and identifies a task by `(seed, experiment_group, dataset, task_id)`. A full public run is complete only when its Spec-derived inventory and atomic completion marker agree; the marker contains only public identity and checksum metadata. P2 validation uses synthetic public records and is not a formal experiment result.
38. M9 P3 uses an independent `m9_runner_canary` result scope for fixed MBPP G1 and HumanEval+ G4 integration checks. Canary records may end in `completed_success` or `failed_official_tests`; the hard gate is successful request, parsing, private evaluation, public-record completion, and leakage verification. Canary outputs never satisfy or create the formal M9 completion marker.
39. The formal M9 Spec is frozen from implementation SHA `d2337d48b835aeb1dba18853d1bb09f121636c27` in freeze commit `6c093306ce9c8e48d051fa6371ea6e3e056a35cc`. The freeze SHA is intentionally kept outside `experiments/m9_experiment_spec.json` to avoid self-reference; formal execution must use the freeze commit and the frozen Spec unchanged.
40. Freeze `6c093306ce9c8e48d051fa6371ea6e3e056a35cc` is invalidated without formal execution because the full M9 CLI only printed its plan and G2-G4 had no effective execution-path integration. Replacement freeze is prohibited until the corrected full loop, group semantics, resume behavior, and openEuler validation are accepted.
41. Corrected M9 execution uses stable protocol messages for G2, compact validated StateVector transfer for G3, and group-scoped FIFO SharedMemory for G4; memory writes contain only safe function/parse/outcome summaries. The corrected G4 Mock and real openEuler canaries passed before replacement freeze generation.
42. Replacement freeze `cc7aac0417afb6acab47baaf7449459692fa9444` is the only valid M9 formal baseline. It fixes corrected Runner implementation `aeddd07c1dabb1ef18df7eac6a3c6d94866fa3e` and replacement Spec SHA `5f85395ccbd8dd1bcb71e23076be42b5250d043be375d40385469e9b2c22a499`; old freeze `6c09330` remains invalid.
43. The frozen M9 formal run executed on openEuler at replacement freeze `cc7aac0417afb6acab47baaf7449459692fa9444` and strictly validated as 240/240 final public records with a matching completion marker and no public prohibited-field leakage. The observed 168 successes and 72 official-test failures are retained as model-quality outcomes; no infrastructure failure is inferred from those records.
44. For this VM only, Hyper-V RSC, vRSS, and VMMQ are disabled on its virtual network adapters after repeated post-boot loss of SSH reachability. This is a host-side transport-stability setting, not a change to openEuler IP, route, DNS, package, certificate, or experiment configuration.
45. M9 post-hoc aggregation reads only the formal `public/` task records and first reruns strict verification against the frozen Spec. It reports task/group/dataset/seed aggregates and four predeclared paired comparisons, pairing `(seed, dataset, task_id)` and using treatment minus control with the frozen 2,000-resample, 95% bootstrap configuration. It does not read private attempts or alter formal records.
46. M10 delivers a static offline Dashboard generated only from sanitized M9 aggregate JSON. The delivery audit rejects private-result fields, credentials, request IDs, and absolute paths, and records checksums for the Dashboard data and HTML. Independent openEuler reproduction is required before the experiment release tag.
63. M9.1 P9.7c 已将批量 Runner 接入独立 public/tasks、Strict Verifier 和 completion marker。旧 freeze `e5f3777` 不包含该完整运行协议，禁止用于正式运行；必须重新生成 Spec 并从完整实现产生新的 freeze。
62. M9.1 P9.7a 引入独立批量 checkpoint/resume 框架，默认 dry-run。该框架未具备公共结果 schema、Strict Verifier 和 completion marker 前，不得启动正式运行；正式执行仍要求显式 freeze SHA。
61. M9.1 P9.7 启动检查发现独立 Runner 只有 canary 入口，缺少批量执行、Checkpoint/Resume、逐条失败继续、Strict Verifier 和 completion marker。禁止在此状态启动正式 240 条实验；先补齐框架并重新验收。
60. M9.1 P9.6 的正式运行入口固定为 freeze SHA `e5f3777`；当前后续文档提交不属于运行代码变更。启动前只允许使用独立 `runs/m9_1/`，不得覆盖 M9 运行目录、结果、Dashboard 或发布标签。
59. M9.1 P9.5 将真实 canary 审计结果固定为两条记录、泄漏错误 0、任务成功数 0；负结果保留。Spec 绑定 V2 运行链 implementation SHA `0c1782e705e261a91748cee59aa06a9922fb70f6`，freeze 候选为 `e5f3777`，正式运行前必须在该 SHA 上复核。
58. M9.1 P9.4 的两项真实 canary 使用独立 `m9_1_real_canary` scope，S2/MBPP 与 S4/HumanEval+ 均返回 `task_success=false`，必须作为真实质量负结果保留。正式实验前仍需独立 public leakage 审计、freeze SHA 绑定和最终门槛检查。
57. M9.1 P9.3 使用独立 S1-S4 Runner 语义，不把 M9 的 G1-G4 配置映射成正式结果。当前仅完成计划/组件配置和 Mock canary；真实 Backend、V2 运行链和真实 canary 仍需单独验收。
56. M9.1 P9.2 先独立实现 Spec Verifier 和 fake canary；由于 M9 Runner 固定 G1-G4，未将其直接复用为 S1-S4，也未执行真实 canary 或正式运行。真实 canary 必须等待 S 组 Runner 语义和独立 Verifier 完成。
55. M9.1 P9.1 从 M9 正式 manifest 复制真实公开 task ID 和顺序，但使用独立 S1-S4、`result_scope`、`conclusion_scope` 和 V2 组件声明。Spec 提交不等于 freeze SHA；正式运行前必须完成独立 Runner/Verifier 门槛、canary、泄漏扫描和 freeze 校验。
54. M9.1 P8 的协作证据来自真实 Runtime 消息 sender 和确定性调用链。逻辑角色不等于独立 LLM 调用；MemoryAgent 当前只证明上下文存储职责，不能虚构为独立 Retriever 模型。冻结 M10 Dashboard 不在本阶段改写。
53. M9.1 P7 使用独立 `gated_shared_memory_v2`，按 dataset、task_group、seed 和 experiment_id 隔离；失败经验保留状态但默认不注入，无合格候选时主动 abstain。`memory_reuse` 与 `memory_effective_reuse` 分开记录，不能将后者解释为因果性能提升；V1 Memory 不修改。
52. M9.1 P6 使用独立 `state_vector_v2` 固定 bytes 布局传递最小状态。编码采用标准库 `struct` 和网络字节序，V2 不修改 V1，不与完整同义文本状态重复注入，当前只通过合成 fixtures 验证。
51. M9.1 P5 使用独立 `compact_protocol_v2` 和本地 registry，握手只在 sequence 开始时执行一次；静态任务、重复参数、StateVector 和 Memory 均通过引用 ID 传递。V2 不改变 `protocol_v1` 或 Text Mode 语义，不接入 M9.1 正式实验；所有测试使用合成 fixtures 和 Mock 范围。
47. M9.1 P1 对既有 M9 公开记录采用“可恢复字段才可聚合”的规则：缺少通信分层、握手、StateVector 等价文本和 Memory 门控字段时，报告必须使用 `unavailable` 并说明原因，不得填 `0`、不得由总 Token 或结果反推。M9 冻结结果保持只读。
48. M9.1 P2 补充聚合只允许使用 M9 正式公开记录中的可恢复字段。通信层分项、Protocol 字节、握手、重复上下文、StateVector 等价文本和编解码耗时、Memory 门控与有效复用、总墙钟时间等缺失字段必须写为 `unavailable` 并说明原因；不得从总 Token、成功结果或已有 M9 结论反推。P2 是无模型调用的历史后处理，不修改 M9 结果、冻结 SHA、Dashboard 或发布标签。
49. M9.1 P3 的任务组分析必须从正式 manifest 读取真实任务身份和顺序。公开聚合仅用于展示 dataset×G1-G4 指标和 G4 已记录的 Memory hit/reuse；不得根据任务名称、总 Token 或成功结果推断未记录的 Memory 门控、因果复用或失败原因。
50. M9.1 P4 保留既有普通配对 Bootstrap，不替换其统计结果；新增 task-cluster Bootstrap 的聚类单位固定为 `dataset + task_id`，每个聚类保留 3 个 seed，`bootstrap_seed=20260711`、`bootstrap_resamples=2000`。跨 seed 的 candidate SHA、成功状态、official-test 全通过状态和总 Token 重复率只描述固定任务、固定模型和 temperature=0 的本次运行相关性，不作泛化或因果结论。
64. M9.1 P9.8 的正式公开记录必须包含完整稳定指标字段。Runner 仅对自身实际执行路径可直接测量的通信、模型、StateVector、Memory、质量和耗时写入数值；没有可靠来源的字段写为 `unavailable`，不得以零值、总 Token 或任务结果推断。批量运行按 dataset、task_group、seed、experiment_group 复用 CompactProtocol V2 sequence，使握手只在首条任务出现；S4 Memory 按 dataset、task_group、seed、experiment_id 隔离。单项异常写入脱敏 `failed_infrastructure` 记录后继续，completion marker 只在所有规范公开记录落盘后写入。旧 freeze `e5f3777` 不包含该加固实现，仍禁止用于正式 M9.1 运行。
65. M9.1 P9.8 在 Windows 和 openEuler 的同一实现 SHA `b529dc1177e94526f41bb6049e6d280fcd56b46f` 通过。openEuler 当时不能解析 `github.com`，但 SSH 可用，因此仅使用 Windows 已推送、已验证提交生成的 Git bundle 执行 `git pull --ff-only`；不修改网络、DNS、远程地址或 Git 历史。openEuler mock dry-run 证明计划为 240 条、零完成记录且不产生 completion marker；这不是正式实验或真实模型调用。
66. M9.1 P9.9 的 Spec 必须绑定 P9.8 已验收实现 SHA `b529dc1177e94526f41bb6049e6d280fcd56b46f`，并继续由冻结 M9 公开任务计划确定生成。Spec 重建只更新 implementation SHA，不修改任务、顺序、模型、seed、生成参数、评测边界、Memory 阈值或统计方法；Spec 提交本身不等于 freeze SHA。只有双平台 Spec、泄漏与 dry-run 门槛全部通过后，才允许单独创建新的 freeze 候选。
67. M9.1 Spec 的正式哈希使用 `experiments.m9_1_verifier.spec_hash` 对解析后的 JSON 做确定性序列化后计算，不使用平台相关的原始文件字节 SHA。Windows CRLF 与 openEuler LF 会导致文件 SHA 不同，但两端确定性 Spec SHA 均为 `fb7d4946fe76a731ae5b44fe626e795345763ddecfc5fa94979eda44051ad81b`；completion marker 也继续使用该算法。
68. M9.1 P9.10 将非空提交 `87c44618538cb662567e0f629055cb62adfc5910` 定为唯一可用的 M9.1 freeze SHA；其运行实现 SHA 为 `b3d85113af279a5e94c4876c6326cb85a78d4aab`，确定性 Spec SHA 为 `122504c83ac175799269207eb396027ad6cbe1efd801e8756a902b90809f82c2`。该候选在双平台完成全量测试、Spec、fake canary 和无模型 dry-run 门槛，并在 openEuler 重新完成 S2/MBPP 与 S4/HumanEval+ 两项真实 canary 的公开审计。S4 canary 失败是保留的质量负结果，不是暂停或调参理由。仅允许在该 freeze worktree 上启动一次正式 240 条运行；旧 `e5f3777` 和 `7c7d0a3` 均禁止用于正式运行。
69. M9.1 P9.11 的首次 240 条正式运行在 `87c4461` 上完成了 Strict Verifier、完整性和公开字段泄漏检查，但被判定为无效的正式计量结果：`execute_item` 将多个含全量 `metric_defaults()` 的字典依次合并，后续默认 `unavailable` 覆盖了先前计算的 Protocol、StateVector 和 Memory 数值。该错误使预注册的通信、状态和记忆主要指标不可用，属于会使正式结果无效的框架错误。240 条公开产物必须保留供审计，不得删除、改写或作为有效 M9.1 结论；修复后必须重新生成 Spec 和 freeze，并重新完成 canary 与一次完整正式运行，不能依据本次结果调参。
70. M9.1 P9.12 保留公开记录的稳定 schema：最终记录只在合并起点调用一次 `metric_defaults()`；Protocol、StateVector、SharedMemory 和模型计量来源均以空字典收集自身实测字段，避免任一来源的默认 `unavailable` 覆盖其他来源的实测值。新增 S4 Mock 全路径回归测试同时断言通信、状态、记忆和模型指标存在真实值。该修复未调用真实模型，不能改变 `87c4461` 首次运行无效、必须重新冻结并重新正式运行的决定。
71. M9.1 P9.12 修复在 Windows 和 openEuler 主工作树的无模型验收均通过。openEuler 以 Windows Git bundle 执行 `git merge --ff-only` 同步到 `47c6647254cce1419b3ea0e2438db0039570ceee`，未更改网络配置、远程地址、历史或 freeze worktree。该阶段只证明计量合并语义和公开 schema 恢复正确；重新生成 Spec、freeze、canary 与正式 240 条运行仍是后续独立门槛。
72. M9.1 P9.13 的新 Spec 仅重新绑定已验收的指标修复实现 `47c6647254cce1419b3ea0e2438db0039570ceee`；不改变 M9 派生的 240 条公开任务计划、模型、参数、评测边界、V2 组件、Memory 门槛或 Bootstrap 方法。其确定性 Spec SHA 为 `3ad520c75bb66e8a4617daa64d6824183cbeaa5a1e1cb01dcd50035f145231f6`，任务计划 SHA 仍为 `c1b4ef24773480b9cd55ab2f774465a6b32955f62d0c0eefe0e4d5c4bf03db4b`。新 Spec 不等于 freeze；必须在包含它的非空提交上重新执行双平台无模型门槛后，才可创建新 freeze。
73. M9.1 P9.14 将提交 `c79fd4826627bf61faf5d90540a014d243a59edd` 作为计量修复后的候选 freeze。该候选在 Windows 与 openEuler 的无模型门槛均通过：Spec 校验为 `valid=true`、计划为 240 条，fake canary 有效，Mock dry-run 为 `planned=240`、`completed=0` 且不产生 completion marker；Windows 全量测试为 `97 passed`，openEuler 为 `96 passed, 1 skipped`。该复核未调用真实模型，未产生新的 canary 或正式结果，也未改变 M9、`v1.0.0-experiment` 或 `87c4461` 的失效审计产物。候选 freeze 仍须在独立 worktree 完成真实 canary 前的冻结复核，复核通过前禁止启动正式 240 条实验。
74. M9.1 P9.15 将计量修复候选固定在 Windows 与 openEuler 的独立 detached worktree `c79fd4826627bf61faf5d90540a014d243a59edd` 复核。私有评测数据保持 Git 忽略且不复制，仅以本地同卷硬链接供既有 Sandbox 测试读取；不得提交、公开或传入任何 Agent 上下文。两端全量测试、Spec、fake canary、Mock dry-run 与 14 项冻结专项测试均通过，dry-run 不产生 completion marker。本阶段只允许进入固定的两项真实 canary 及其独立公开字段泄漏审计，正式 240 条运行继续禁止。
75. M9.1 P9.16 在候选 freeze `c79fd4826627bf61faf5d90540a014d243a59edd` 的 openEuler detached worktree 仅执行预注册 S2/MBPP 与 S4/HumanEval+ 真实 canary。S2 成功，S4 因候选解析失败而失败；两者均作为真实质量结果保留，不据此调参、重试或改题。两条脱敏公共记录通过独立审计和禁止字段/路径扫描，`public_leakage_count=0`，且未生成正式 completion marker。至此运行前门槛完成，仅允许在相同候选 freeze 上启动一次完整 240 条正式运行；不得以 canary 结果改变 Spec、组件、模型、任务、顺序或统计方法。
76. M9.1 P9.17 的唯一有效正式计量输入为 openEuler 独立 worktree 在 freeze `c79fd4826627bf61faf5d90540a014d243a59edd`、Spec SHA `3ad520c75bb66e8a4617daa64d6824183cbeaa5a1e1cb01dcd50035f145231f6` 上生成的 240 条公开 final records。该运行已通过 Strict Verifier 与公开泄漏审计，后续只能基于其公开结果聚合、统计和报告；不得据此调参、重跑或变更预注册任务、组件、模型、顺序、参数与统计方法。`87c4461` 的旧 240 条结果及其公开审计产物继续保留，但因已记录的指标覆盖错误排除在有效 M9.1 计量结论之外。
77. M9.1 P9.18 的公开聚合器必须同时支持 `python -m scripts.aggregate_m9_1_results` 和从仓库根目录直接执行 `python scripts/aggregate_m9_1_results.py`；入口兼容处理只使用标准库并不改变聚合定义、冻结 Spec 或正式记录。聚合仍先运行 Strict Verifier，且仅允许读取 `public/tasks`，将不可恢复字段保留为 `unavailable`，不得通过模型调用、私有产物或结果反推补值。
78. M9.1 正式公开记录中的 Memory 指标是同一 sequence 内的累计计数，后处理必须按 `experiment_group + dataset + group_id + seed` 和 `plan_index` 还原逐任务增量后再汇总；dataset、task-group 与 seed 输出必须保留 `experiment_group`。Protocol 握手计数因 Runner 差分基线时机无法从正式记录可靠恢复，必须报告为 `unavailable`，不得将记录中的零值解释为未执行握手。该后处理修正不改变正式记录，也不允许重跑模型。
82. M10 正式实验采用 `87258a0841bce3eb10e0feea71412ac37d91710d` 作为 cross-dataset formal freeze。HumanEval+ 必须先通过 8 条 H1 canary 和 40 条 H2 单 seed sequence 后，才允许启动 MBPP + HumanEval+ 的 240 条正式实验；本次 H1/H2 均通过，因此 240 条正式运行有效。

83. M10 正式统计将 seed 42/43/44 视为 temperature=0 下的确定性技术重复，而不是独立随机样本。正式报告必须同时给出 raw record count、effective unique task count、effective cluster count 和 technical replicate count；质量推断以 task_id cluster 为主要统计单位。不得把退化为点值的 bootstrap CI 解释为强统计稳定性。

84. M10 方案解释固定为：C3 是通信层主方案；C4 是 Safe Compiler、Memory routing、Novelty Gate 等端到端消融；C2 是 JSON 协议对照。C4 在当前 Safe Compiler 策略下 Provider Prompt Token 未低于 C1，因此不能声明 C4 已稳定实现 Prompt Token 节省；只能声明它在本次正式记录中维持与 C3 接近的 wire saving 和相同质量。

85. `runs/m10/mbpp_preformal_3seed_20260719/` 继续作为作废诊断目录，不得纳入正式聚合；有效 MBPP 预正式目录为 `_v2`。正式目录 `runs/m10/formal_cross_dataset_240_20260719/` 独立保留，不覆盖 Canary、预正式或诊断结果。公开结果不得包含 candidate code、private tests、raw response、private traceback、API 凭据或本地绝对路径。
86. M10 Windows 正式结果的计数口径统一为：`effective_unique_task_count=20` 和 `quality_cluster_count=20` 表示跨 MBPP 与 HumanEval+ 的唯一任务质量簇；`group_task_cell_count=80` 表示 20 个任务乘以 C1-C4 四组后的协议/候选一致性单元；`technical_replicate_count=160` 表示三个 temperature=0 seeds 产生的额外确定性技术重复。后续不得把 `effective_cluster_count` 同时用于 20 和 80 而不解释。

87. M10 通信 saving 的三 seed 点值区间只允许命名为 `seed_replicate_ci` 或 deterministic sequence result；task-level uncertainty 必须另行报告 `task_cluster_bootstrap_ci` 和 `dataset_stratified_bootstrap_ci`。Windows 正式结果中 C2 的 task-cluster CI 不是点值，说明 seed-replicate interval 不能代表任务层统计不确定性。Break-even 必须同时报告 MBPP、HumanEval+ 和 pooled，避免 pooled 结果掩盖 MBPP C2 第 4 轮才 break even。

88. M10 质量非劣状态 `true` 的语义限定为本次固定 20 个唯一任务、固定模型、temperature=0 推理设置下的配对差值为 0。不得将其扩展为所有代码任务的统计非劣证明，不得将三个 deterministic seeds 解释为独立随机样本。openEuler 复现通过前，Windows 结果仍不能作为最终跨平台结论。
89. M10 openEuler 复现固定使用 formal freeze `87258a0841bce3eb10e0feea71412ac37d91710d` 和 source tree hash `fcdef8780279fae9a4ca1736926d6843e967cfef`。openEuler runner、Tokenizer、Parser、Sandbox、official evaluator、协议计量和公开聚合均在 openEuler 24.03-LTS-SP3 VM 中执行；模型服务使用同一 Windows-hosted llama.cpp GGUF，并通过 SSH reverse tunnel 暴露为 openEuler 的 `127.0.0.1:8000`。因此该复现可证明 openEuler runner 与协议/评测跨平台一致，但不得表述为 openEuler 本机加载模型权重。

90. M10 openEuler O1/O2 门控均通过后才启动 240 条正式复现。正式 openEuler 结果与 Windows 在 wire bytes、Provider Prompt/Completion Token、candidate SHA、task success 和 official-test pass count 上完全一致，`cross_platform_reproduction_status=reproduced`。最终可声明结论限定为固定任务、固定模型 artifact、固定 temperature=0 推理设置下 CompactProtocol V3 显著降低 Agent 间 Wire Bytes 且观察质量与 Text baseline 相同；不得外推到所有 Agent 系统或所有代码任务。
91. M10 最终交付固化阶段只允许整理公开证据、报告、Manifest、复现脚本和审计结果，不允许修改 M10 formal freeze 核心实验代码、不允许重跑 240 条正式实验、不允许覆盖 Windows/openEuler 正式目录，也不允许触碰 M9/M9.1 冻结数据、Spec、Dashboard 或标签。

92. M10 跨平台复现状态必须拆分为 Runner/协议栈复现和本机模型推理复现两个维度。本次记录为 `runner_protocol_reproduction_status=reproduced`、`native_inference_reproduction_status=not_run`、`cross_platform_client_reproduction_status=reproduced`、`full_native_cross_platform_inference_status=unavailable`。`native_inference_not_run_reason` 固定为 `insufficient_openEuler_VM_memory_and_remote_model_service_used`；报告可声明 openEuler Runner 复现协议、通信计量、Prompt、候选输出和评测结果，但不得声明 openEuler VM 本机加载或部署了 Llama 3.1-8B GGUF。

93. 最终 Claims Matrix 限定所有结论的允许和禁止表述：C3 只能声明在固定 20 个代码任务、固定模型 artifact 和 temperature=0 设置下 pooled Wire Bytes 降低 66.39%；C4 只能声明保持完整 Prompt 语义后 Wire Bytes 降低 66.62% 且观察质量一致；质量结论限于本次固定任务配对差值为 0；三个 seed 是确定性技术复现，不是独立随机样本；StateVector/Memory 只证明通信字节被独立计量，不证明单独提升总体质量。
94. M11 作为独立增强阶段从 M10 RC `68f86a5e00edb24a39c0b6203d6184be91a8813a` 分支启动，目录限定为 `experiments/m11/`、`runs/m11/`、`reports/m11/`、`evaluation/m11/` 和 `tests/m11/`。M11 不修改 M9/M9.1 冻结数据、Spec、结果、Dashboard、标签，也不修改 M10 formal freeze `87258a0841bce3eb10e0feea71412ac37d91710d` 或 M10 正式 records。

95. M11 角色命名固定为 Planner、Retriever、Solver、Executor Tool、Critic、Summarizer。候选实现由 Solver Agent 负责；除非真实生成 public tests，否则不得使用 TestGen 名称。Executor 是工具，不计为 LLM Agent；只有真实独立 `backend.generate()` 或等价独立模型推理过程才能计入 llm-backed Agent。

96. M11 阶段 1 的 Transport/Frame 实现只作为离线门控骨架：固定二进制帧头、checksum、payload length 校验和 TransportReceipt 已实现；`InMemoryTransport` 仅用于单元测试，`TcpSocketTransport` 与 `UnixSocketTransport` 当前仍为接口占位，不得作为真实 Transport 证据。真实 canary 前必须实现并验证实际 socket/IPC send/recv、ACK/retry/reconnect，并冻结 payload codec。

97. M11 保留现有 33-byte `StateVectorV2`，不设计不兼容的新 StateVector。M11 需要证明 state_created、state_registered、state_sent、state_received、state_resolved、state_validated 和 state_used_in_* trace；只有 SV2 相比 SV1 产生可审计决策差异时，才能声明 StateVector 被实际用于决策。

98. M11 Memory 主结果必须来自真实公开任务经验，MemoryRecord 不得包含 candidate code、raw response、private/official tests、private traceback 或 reference solution。Memory hit、accept、reuse、applied、helpful、harmful 必须分开；单纯命中或注入不能算 helpful。

99. M11 当前 sandbox fallback 能力级别固定为 `process_timeout_only`，只能声明静态危险模式阻断、subprocess timeout 和输出截断，不得声明完全安全或与 Linux namespace 等价。openEuler 强隔离能力必须在后续阶段单独审计。
100. M11 Stage 2 的 Windows 本地 TCP Transport 采用 AF_INET loopback OS socket，发送端以 `socket.send()` 返回值累计 `actual_bytes_written`，接收端以 `recv()` 返回值累计 `actual_bytes_read`。该指标命名为 application-layer bytes，不包含 TCP/IP/Ethernet header，不得与 Provider Token 混用。当前 ACK/retry/reconnect 只有字段和基础 reconnect fixture，完整状态机未冻结前不得作为正式通信证据。

101. M11 进程级 Agent 真实性以 worker 进程内 provider 调用为准。Broker 可以启动 worker、发送公开 prompt、收集 trace，但不得替 Agent 调用模型。Stage 2 Windows mock gate 仅证明独立进程和 request trace 机制，不等于真实模型多 Agent 证据；真实 canary 前仍需在相同 worker 架构中调用真实 OpenAI-compatible endpoint。

102. M11 Codec 决策保持阻塞状态：首选 Canonical CBOR，fallback 为 ordered MessagePack；当前 Windows 环境 `cbor2` 和 `msgpack` 均不可用，openEuler 依赖一致性未验证。按预注册规则，不允许用 UTF-8 JSON 冒充冻结二进制协议，不允许创建 M11 freeze，不允许运行 real canary。

103. M11 真实 task_id 绑定已基于 MBPP-Sanitized 公开字段完成，禁止使用 official/private tests、reference solution、M10 成败或候选输出进行任务选择。当前 task manifest、negative control、Memory policy 和 sandbox policy 均是 freeze 前候选文件；只有 codec、openEuler offline gate、真实 socket gate 和全部审计通过后，才能创建 `experiment: freeze authentic M11 real canary`。
104. M11 Stage 2.5 的端到端真实性门控必须以真实 TCP Frame 连接 Worker 链，而不是复用 multiprocessing Pipe 作为角色间消息通道。Broker 可以使用控制通道启动和关闭 Worker，但 Planner、Retriever、Solver、Critic、Summarizer 的跨角色输入输出必须经由 AF_INET loopback socket 发送、接收、校验和解析；Broker 不得调用 provider。

105. M11 Codec 当前选择 Canonical CBOR，固定候选依赖为 `cbor2==5.6.5`，Windows 仅能证明本地 candidate gate 和 golden vectors。openEuler 安装与 golden vector parity 未验证前，`codec_frozen=false` 且不得创建 M11 Freeze；不得用 UTF-8 JSON 冒充冻结二进制协议。

106. M11 任务重审不使用模型结果、M10 成败、candidate output、official/private tests 或 reference solution。Family B 收窄为数组搜索、选择与顺序统计；Negative Control 排除列表和字符串核心任务，改为标量数值/几何任务。该 task plan 仍是 freeze 前候选，必须等待 openEuler offline gate 和 codec parity 后才能 freeze。
107. M11 V8 将 transport evidence 的结论限定为原始 runtime ledger 的独立重建：sender 与 receiver 分别写入显式启用的 JSONL，verifier 不采信 summary 的成功布尔值；跨进程因果只使用消息、payload 摘要、session 摘要、角色和 epoch，不使用不同进程的单调时钟排序。Windows 本地通过不构成 openEuler 结论，也不改变 Freeze、Stage 3、真实 Canary 或正式实验的前置条件。

108. M11 V8R3R4 Stage 3 review is a documentation and evidence-review milestone, not a Freeze creation. The accepted review input is the existing V8R3R4 Windows evidence, imported openEuler evidence, verifier outputs, security audits, manifests, and fixed result archive hash. The review sets `stage3_review_passed=true` and `eligible_for_freeze_candidate=true`, while `freeze_created=false`, `real_canary_started=false`, `ten_task_experiment_started=false`, and `push_merge_tag_status=none` remain unchanged until a separately authorized phase changes them.
