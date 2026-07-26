# Status

## 2026-07-26 M11 V8R3R4 Stage 3 review complete

Stage 3 review for V8R3R4 is complete from existing evidence only. The review artifacts are `docs/stage3/STAGE3_REVIEW_ZH.md` and `docs/stage3/stage3_status.json`. The review did not rerun experiments, modify formal evidence, alter result archives, change hashes, or create a Freeze, Canary, ten-task experiment, merge, push, or tag.

The review records `stage3_review_passed=true` and `eligible_for_freeze_candidate=true`. It keeps `metadata_commit_created=false`, `freeze_created=false`, `real_canary_started=false`, `ten_task_experiment_started=false`, and `push_merge_tag_status=none`. The openEuler topology remains Windows-hosted remote provider inference; it is not Linux-native model loading.

## 2026-07-26 M11 V8R3R4 dual-platform formal acceptance

R3R4 is the accepted V8R3 result. The Windows run is `runs/m11/stage2_5_v8r3r4_windows_formal_20260725/`; the independently imported openEuler result is `runs/m11/stage2_5_v8r3r4_openeuler_formal_20260725_import/stage2_5_v8r3r4_openeuler_formal_20260725/`. Both raw-artifact verifiers returned `valid=true`, both security audits returned `valid=true`, and the normalized freeze input manifests, family order, and group definitions are identical.

The openEuler result archive is `release/private/m11_openeuler_v8r3r4_results_20260725.tar.gz`, size `239190`, SHA256 `db097c5658e269d08387190d2a7608de68eb5d73905aacedfec07136996c81a7`. Its 47 tar members passed the path/type security audit. On both platforms, Text/Protocol logical inputs match, sender/receiver accounting reconciles, StateVector is used in Solver, and PSM records nonzero Memory injection and reuse. The provider topology is explicitly Windows-hosted remote inference; this is an openEuler runner/protocol reproduction, not native Linux model loading.

`openeuler_v8r3_gate_passed=true` and `eligible_for_stage3_review=true`. `metadata_commit_created=false`, `stage3_started=false`, `freeze_created=false`, `real_canary_started=false`, `ten_task_experiment_started=false`, and `push_merge_tag_status=none` remain unchanged.

## 2026-07-25 M11 V8R3R3 openEuler reproduction diagnostic

R3R3 completed all four frozen groups on Windows and openEuler 24.03-LTS-SP3. Each platform's raw-artifact verifier returned `valid=true`; the openEuler result archive is SHA256 `42fc84ddf18b557efedf4ec8f7a5126a28c289386c8b3e2848b918a3388dc604`, has 47 safe tar members, and was independently rechecked on Windows with the exact bundled Linux Git context. However, cross-platform promotion is blocked because five text input manifest entries differ only in raw CRLF/LF bytes. R3R3 therefore remains a preserved diagnostic result: `openeuler_v8r3_gate_passed=false` and `eligible_for_stage3_review=false`.

The current bounded next milestone is R3R4: normalize UTF-8 input line endings for freeze hashes, rebuild the offline bundle, then rerun the unchanged four groups on both platforms. No Stage 3, Freeze, Canary, ten-task experiment, push, merge, or tag has occurred.

## 2026-07-25 M11 V8R2 Windows formal public-evidence run

The isolated Windows formal evidence run is `runs/m11/stage2_5_v8r2_windows_formal_20260725/`.  It freezes fifteen public tasks, public task-level Executor vectors, model settings, Memory V2 policy, and Canonical-CBOR ablation transport.  It contains four independently executed groups: Full, No Critic, No Retriever, and No Memory.  The Full group recorded a natural public-test repair path (eight first-attempt failures; two repairs succeeded), so no fault-injection diagnostic was used.

The raw-artifact verifier returned `valid=true`: task-level public Executor schema, worker/PID/request traces, two-attempt bound, ablation invariants, Memory time/scope isolation, Text/Protocol logical payload parity, unique socket-write accounting, manifest, and security scan all passed.  The measured Full value was `68820` actual socket-write bytes.  The same Full logical message flow replayed as Text used `25272` bytes and Canonical-CBOR Protocol used `23586` bytes (`-6.6714%`).  The observed final success rates were Full `0.6000`, No Critic `0.6667`, No Retriever `0.6667`, and No Memory `0.6667`; these are bounded observations, not a general-quality claim.

The evidence archive passed its path-safety audit (`35` members, no invalid members; SHA256 `e42986d8397a39385d41ecff91db11b121c94725c86a3bda48e4d5fea55d8343`).  This Windows-only evidence does not start openEuler, Stage 3, Freeze, Canary, or a ten-task experiment; `openeuler_v8r2_gate_passed=false` and `eligible_for_stage3_review=false` remain unchanged pending a separately authorized openEuler reproduction.

## 2026-07-24 M11 V8R2 Windows real-agent candidate gate

V8R2 is isolated on `experiment/m11-v8r2-real-agent-cost-memory`.  The Windows-only candidate gate ran the frozen 15 public tasks in both Text and Canonical-CBOR Protocol modes against `local-llama31-8b-instruct` at the local logical endpoint.  Planner, Solver, and Critic made independent provider requests from separate TCP worker PIDs; each mode recorded 62 provider traces.  A fixed public repair fixture recorded an actual first-candidate public failure, Critic request, second Solver request, changed candidate hash, and final public syntax/interface pass.

The evidence directory is `runs/m11/stage2_5_v8r2_windows_real_agent_20260724_attempt2/`.  The independent verifier reconstructed role traces, public repair-loop ordering, task membership, frozen Memory V2 policy, raw receipt accounting, manifest entries, and the evidence security scan from files rather than the gate summary.  It returned `local_independent_verification_valid=true`, `security.valid=true`, and `issue_count=0`.  Observed `protocol_total_bytes` were Text `232038` and Protocol `220419` (Protocol delta `-11619`, or `5.0074%` lower); these are bounded Windows observations, not an openEuler or general performance claim.

This stage did not create a metadata commit, Freeze, Stage 3 entry, real canary, or formal experiment, and did not push, merge, or tag.  `openeuler_v8r2_gate_passed=false` and `eligible_for_stage3_review=false` remain required until the same frozen evidence is reproduced and independently verified on openEuler.

## 2026-07-22 M11 V7 openEuler production ACK Gate passed

V7 commit `497e5364c32afdc344a63054c281b4b72cf043fa` with tree `34b8bf2ac6c6481e004c7c2d7fdc53dcf12563da` passed the openEuler Gate for production role-transport ACK integration. The local V7 bundle is `release/private/m11_openeuler_gate_bundle_v7_20260722.tar.gz`, size `9906004`, SHA256 `55b35ada5c1e57941d5a3128aa33ad72a0612409022091445a25102e8384bfbd`. The downloaded result package is `release/private/m11_openeuler_gate_results_v7_20260722.tar.gz`, size `40358`, SHA256 `94af96dd012e753e3eff13bd4d241bddaf7e58325d07a46bb988d93afe003059`; local and remote hashes match.

The V7 production ACK integration audit is `integrated`; production importers are `runtime/tcp_agent_broker.py`, `runtime/tcp_agent_worker.py`, and `runtime/end_to_end_process_runtime.py`. openEuler evidence verifies the standalone ACK component, production Golden ACK, production retry, production reconnect, Golden, Unix Socket, Agent, StateVector, Memory, and Sandbox gates. Production Golden used 5 role worker PIDs, broker provider request count `0`, ACK-required message count `12`, ACK sent/received `12/12`, missing ACK count `0`, data byte match ratio `1.0`, and ACK byte match ratio `1.0`. Retry and reconnect each triggered and succeeded once, with duplicate application dispatch count `0`.

Processed dataset provenance is verified with `source_type=immutable_prior_gate_fixture` from the SHA-verified V6 openEuler bundle `209589546226770569961744f1434b1b094ed4aa5db62e7a93e3923538a5bdbb`; V5 and V6 processed datasets are identical, dirty-workspace data was cross-check only, and synthetic substitutes are rejected. The openEuler result reports Preflight `true`, Git context `true`, processed dataset `true`, `tests/m11` as `39 passed`, and full suite as `171 passed, 1 skipped, 0 failed`. The result package security scan is `valid=true`.

Current V7 status is `openeuler_v7_gate_passed=true`, `production_ack_integrated=true`, `processed_dataset_provenance_verified=true`, and `eligible_for_stage3_review=true`. This does not enter Stage 3, does not create a Freeze Candidate, does not start Real Canary, does not start the formal 10-task experiment, and does not push, merge, or tag. The next step is a new Stage 3 V3 worktree and review; the two failed Stage 3 worktrees remain historical and must not be reused.

## 2026-07-22 M11 V7 production ACK and processed dataset provenance

V7 has integrated the V6 application ACK component into the production TCP broker/worker role path. ACK-required `ACTION` messages for Planner, Retriever, Solver, Critic, and Summarizer use explicit application-level ACK frames over real AF_INET sockets. The implementation includes pending tracking, bounded retry, live-session duplicate suppression, and controlled reconnect resend in the same worker process. Windows targeted production ACK tests, `tests/m11`, and Windows production ACK evidence pass. This does not claim that openEuler V7 Gate, Stage 3, Freeze, Real Canary, or the formal 10-task experiment has run.

The full-suite blocker was the absence of real processed datasets in the independent V7 worktree. The accepted source is now the SHA-verified V6 openEuler gate bundle with `source_type=immutable_prior_gate_fixture` and bundle SHA256 `209589546226770569961744f1434b1b094ed4aa5db62e7a93e3923538a5bdbb`. V5 and V6 bundle dataset files are identical, and dirty-workspace files were used only as cross-checks. Synthetic fixtures are explicitly rejected as substitutes. With the provenance manifest and materializer/verifier, the original 24 failing nodes pass, `tests/m11` passes, and the full suite passes locally and in an isolated Git worktree. No V7 commit, bundle, openEuler result, Stage 3, or Freeze has been created by this status entry.

## M11 openEuler Gate V6 ACK evidence repair（2026-07-21）

V5 openEuler Gate 的 Stage 3 独立复核发现 `evidence/tcp.json` 中 `ack_count=0`，因此 V5 不再具备 Stage 3 准入资格。本阶段只修复应用层 ACK 证据：新增真实 AF_INET 应用层 ACK gate，覆盖正常 ACK、ACK timeout retry 和 reconnect resend，并新增 verifier 拒绝 `ack_count=0`、缺失 ACK、伪造 verified status、ACK/data 字节不一致等情况。

本阶段不进入 Stage 3，不创建 Freeze Candidate，不运行 Real Canary，不运行正式 10-task 实验，不修改任务集合、阈值、seed、temperature、评价口径、历史测试或 M9/M9.1/M10 freeze。

## M10 MBPP 三 seed 预正式实验完成（2026-07-19）

已在本地 checkpoint freeze `72bb166e901b129875384413df0e43c53c6daafc` 上完成 M10 MBPP 三 seed 预正式实验。source tree hash 为 `2a60185129613572c6f6cc541697844a666b64e6`，分支为 `experiment/m10-compact-protocol-v3`。本阶段未运行 HumanEval+，未运行 240 条正式实验，未 push，未合并 main，未修改 M9/M9.1 冻结数据、Spec、报告、Dashboard 或标签。

结果目录为 `runs/m10/mbpp_preformal_3seed_20260719_v2/`，图表目录为 `reports/m10/mbpp-preformal-3seed-figures-20260719-v2/`。首次 `runs/m10/mbpp_preformal_3seed_20260719/` 因 `duplicate_registration_bytes` 口径错误作废，仅作为诊断保留；修正后重新冻结并从头运行 `_v2`。最终审计 `valid=true`，record count `120`，semantic hash match rate `1.0`，prompt semantic coverage rate `1.0`，infrastructure failure `0`，unknown reference count `0`，public leakage count `0`。

每个 seed 的结果相同：C1 wire `12762`、Provider Prompt Token `1444`、task success `8/10`、official tests `25/31`；C3 wire `4303`、wire saving `66.28%`、Provider Prompt Token `1444`、task success `8/10`、official tests `25/31`；C4 wire `4263`、wire saving `66.60%`、Provider Prompt Token `1444`、task success `8/10`、official tests `25/31`。pooled 结果为 C1 `38286` wire、C3 `12909` wire、C4 `12789` wire；C3/C4 pooled wire saving 分别为 `66.28%` 和 `66.60%`。C3/C4 break-even round 均为 `1`，duplicate registration bytes 为 `0`。

质量配对中 C2_vs_C1、C3_vs_C1、C4_vs_C1、C4_vs_C3 的 observed success delta 均为 `0.0`，paired success agreement rate 均为 `1.0`，paired bootstrap 95% CI 与 task_id cluster bootstrap 95% CI 均为 `[0.0, 0.0]`，`quality_noninferior_status=true`。C1/C3/C4 成功任务集合完全一致；共同失败任务为 `mbpp_sanitized:434` 和 `mbpp_sanitized:794`，按模型质量失败保留。

本轮满足进入 240 条正式实验的 M10 预正式工程、通信、质量和 Prompt 条件，但结论仍限于 MBPP 三 seed，不包含 HumanEval+；不得声明完整 M10 正式结论。下一步只能在用户明确授权后，以当前或新冻结版本启动 240 条正式实验。

## M10 C4 Safe Compiler 质量修复（2026-07-19）

已定位 C4 相比 C1/C3 少成功 1 个任务的问题。修复前 `runs/m10/real_sequence_seed42_registry_dedup_20260718_v2/` 中唯一 C4 独有失败任务为 `mbpp_sanitized:794`：C1/C3 均为 task success true、official tests `3/3`，C4 为 task success false、official tests `0/3`。新增 Prompt 语义覆盖审计后确认 function name、signature 和完整公开 description 均保留，`prompt_semantic_coverage_rate=1.0`，失败不是任务字段被 compiler 删除，而是 C4 Sparse Routing 在后续轮次停止注入仍有效的公开 Memory。

已新增 `prompt_semantic_coverage` 和 Safe Compact Prompt Compiler：任务语义必须无损保留，Memory 只能附加在完整任务语义之后；Memory 冲突或超预算时删除 Memory，不裁剪任务；控制字段、registry、handshake 和 receiver 元数据不得进入模型 Prompt。C4 现在每轮对通过 Gate、无冲突且在预算内的公开 Memory 进行安全附加，通信层仍使用 receiver-known cache 与短 ID。

已对 `mbpp_sanitized:794` 运行 A-H 反事实消融，目录为 `runs/m10/counterfactual_mbpp_794_safe_compiler_20260718/`。结果显示无 Memory 的 B/C/G 均失败，带 Memory 的 A/D/E/F/H 均通过，因此根因为 Sparse Routing/Memory 注入策略，而非 Novelty Gate、canonical semantics 或基础设施。

修复后重新运行 MBPP、seed 42、C1-C4 各 10 轮，共 40 条真实请求，最终有效目录为 `runs/m10/real_sequence_seed42_safe_compiler_20260718_v2/`，图表为 `reports/m10/real-sequence-seed42-safe-compiler-figures-20260718-v2/`。审计 `valid=true`，semantic hash match rate `1.0`，prompt semantic coverage rate `1.0`，infrastructure failure `0`，unknown reference count `0`。最新指标：C1 `12762` wire bytes、`1444` provider prompt tokens、`9/10` success、`28/31` official tests；C3 `4303` wire bytes、`66.28%` wire saving、`1444` provider prompt tokens、`9/10` success、`28/31` official tests；C4 `4263` wire bytes、`66.60%` wire saving、`1444` provider prompt tokens、`9/10` success、`28/31` official tests。C4 与 C1/C3 成功任务集合完全一致，但 Provider Prompt Token 不再低于 C1。

质量非劣继续按 C2_vs_C1、C3_vs_C1、C4_vs_C1、C4_vs_C3 分别输出；四项 observed delta 均为 `0.0`，paired agreement 均为 `1.0`，但当前只有 10 个 paired tasks，状态均为 `insufficient_sample`。因此当前满足启动 MBPP 三 seed、120 条预正式实验的工程条件，但仍不能声明正式 M10 结论；下一步只能在用户单独授权后运行 MBPP 三 seed 120 条预正式实验。

## M10 CompactProtocol V3 独立实验

### M10 真实模型 Canary 验证（2026-07-18）

已使用本机 `llama-server` 的 OpenAI-compatible API 完成 bounded real-backend canary。运行目录为 `runs/m10/real_canary_20260718/`，结果范围为 `m10_real_backend_canary`：MBPP、seed 42、C1-C4 每组 2 轮，共 8 条真实请求。使用本地 Llama 3.1-8B tokenizer，`tokenizer_source=llama_3_1_8b_local`；semantic hash 一致率 `1.0`，基础设施失败 `0`。公开记录审计 `valid=true`、错误数 `0`；聚合写入 `runs/m10/real_canary_20260718/aggregate.json`，图表写入 `reports/m10/real-canary-figures-20260718/`。

本次结果仅证明真实服务、协议编码/解码、Prompt Compiler、tokenizer 计数和公开记录审计链路可运行，不构成 M10 正式实验结论。2 轮样本中，C2/C3/C4 相对 C1 的 wire bytes 节省率分别为 `-0.2096`、`-0.6657`、`-0.0547`；C4 的 provider prompt tokens 出现下降，但 task success 仍为 `unavailable`。因此不得据此宣称达到 Spec 中的节省率或质量非劣目标。

### M10 单 seed 十轮真实序列 Canary

### M10 Registry 去重修复与质量口径修正

已修复 C3/C4 中 V3 registration 按 receiver 重复发送的问题：`SessionRegistry` 改为 sequence 级共享 registry，scope 为 dataset + seed + experiment group；同一 canonical 内容只注册一次，后续 receiver 只通过 session-local 短 ID 引用。本地 register、resolve 和 cache lookup 不计入 wire bytes；审计要求 unknown reference 为 `0`，同一短 ID 不得重复 `registration_required=true`。Memory 仍在 5-task group 边界重置注入状态，但 Protocol Session、capability、schema/template handshake 不重置。

修复后重新运行 MBPP、seed 42、C1-C4 各 10 轮真实 canary，共 40 条请求，目录为 `runs/m10/real_sequence_seed42_registry_dedup_20260718_v2/`，图表为 `reports/m10/real-sequence-seed42-registry-dedup-figures-20260718-v2/`。公开审计 `valid=true`、semantic hash 一致率 `1.0`、基础设施失败 `0`、unknown reference 总数 `0`。C3 wire bytes 从修复前 `18966` 降至 `4303`，相对 C1 的节省率从 `-0.4861` 改为 `0.6628`；C3 registration bytes 从 `18039` 降为 task registration `3083` + memory registration `176` + capability registration `117`，action frame 为 `540`，state full/delta 合计 `308`。

新结果中累计 wire bytes 为 C1 `12762`、C2 `12449`、C3 `4303`、C4 `4263`；Provider Prompt Token 为 C1/C2/C3 `1444`、C4 `1268`。质量统计不再使用全局 `quality_noninferior`，改为逐组输出：C2_vs_C1 与 C3_vs_C1 成功任务集合相同，状态为 `insufficient_sample`；C4_vs_C1 与 C4_vs_C3 观察差异为 `-0.1`，paired CI 下界 `-0.3`，状态为 `false`。因此当前不满足启动 120 条预正式实验的条件，原因是 C4 质量非劣门槛未通过，且样本仍仅为 MBPP 单 seed。

已在 Windows 本地 `llama-server` 上执行 M10 单 seed 真实序列 canary：MBPP、seed 42、C1-C4 各 10 轮，共 40 条真实请求；未运行 240 条正式实验，未修改 M9/M9.1 冻结数据。运行目录为 `runs/m10/real_sequence_seed42_20260718/`，聚合为 `runs/m10/real_sequence_seed42_20260718/aggregate.json`，图表写入 `reports/m10/real-sequence-seed42-figures-20260718/`。公开审计 `valid=true`、错误数 `0`，semantic hash 一致率 `1.0`，基础设施失败 `0`。

本轮修正了报告中 tokenizer 状态表述：mock canary 仍允许 Token 为 `unavailable`，真实后端模式必须加载 `M10_TOKENIZER_PATH`，本次 tokenizer 为 `llama_3_1_8b_local`。Runner 已新增逐轮、逐消息字节明细，覆盖 handshake、registration、action frame、state full/delta 和 memory reference，并输出固定成本 H、每轮成本 P、Text 每轮成本 B 与 break-even round。C3 高于 C1 的主要原因不是本地操作误计或完整 hash ID 直接作为 action frame，而是对 Retriever、Executor、Summarizer 三个 receiver 重复发送 task、memory、capability 注册：C3 的 18,966 bytes 中 registration 为 18,039 bytes，action frame 仅 540 bytes，state full/delta 合计 308 bytes。

10 轮 canary 中，累计 wire bytes 为 C1 `12762`、C2 `12449`、C3 `18966`、C4 `10663`；相对 C1 的 wire-byte 节省率为 C2 `0.0245`、C3 `-0.4861`、C4 `0.1645`。成本模型给出 C2 break-even round `4`、C4 break-even round `3`、C3 无 break-even。Provider prompt tokens 为 C1 `1444`、C2 `4083`、C3 `1444`、C4 `1268`。official-test 质量为 C1/C3/C4 均 `8/10` task success、`25/31` official tests passed，C2 为 `0/10` task success、`0/3` official tests passed；质量非劣为 `false`，不得宣称正式 M10 质量非劣成立。

已在独立分支 `experiment/m10-compact-protocol-v3` 建立 M10 通信效率实验框架。C1-C4 使用相同公开语义对象和关联任务设计；V3 新增二进制 Action Frame、session-local 短 ID、receiver-known 注册缓存、State Delta、Novelty Gate 和最小 Prompt Compiler。该阶段不修改 M9/M9.1 正式结果或冻结标签。

此前完成 MBPP、seed 42、每组 2 轮的 mock canary，共 8 条记录。semantic hash 一致率为 `1.0`，基础设施失败为 `0`。mock backend 不产生 Provider Token 或 task success，因此相关质量指标保持 `unavailable`；真实后端 canary 已单独记录，仍未启动大规模正式实验。

## 最终提交前一致性修复与精简

当前分支在冻结实验之后修复了 V2 引用执行语义：Protocol 继续只传 StateVector 与 Memory 引用 ID，Executor 现在解析 33-byte StateVector、验证目标角色和阶段，并只注入一次公开状态与已门控的安全 Memory 摘要。该修复未重新运行或修改 M9/M9.1 正式记录；M9.1 报告仍绑定 `c79fd4826627bf61faf5d90540a014d243a59edd`。

Memory 注入 Token 在当前代码中标记为 `whitespace_v1` 估算，`memory_injected_bytes` 只统计真正进入执行上下文的 Memory JSON。README、总体设计、证据矩阵和最终技术报告已按两条运行链与冻结范围统一；真实承诺书仍待参赛主体提供。

Windows 专项测试为 `31 passed`，全量测试为 `120 passed`；openEuler 同代码专项测试为 `31 passed`，全量测试为 `119 passed, 1 skipped`。两端离线 Dashboard 的 `data.json` SHA-256 均为 `a82d349fa12f2a4d7a8ba286cd36e07f091fa1ba666749b05fe2918c442c6f69`，`index.html` SHA-256 均为 `63216c7acbfb5368c08b0fecbdee6b9f3a984d9cf4a976883dd4c91c6e493148`。交付审计中 44/44 tracked Markdown 通过、20/20 必需文档存在、受保护版本均可解析；严格结果仍为 `valid=false`，唯一缺口是真实签署的参赛承诺书。

## 中文演示 PPT 与视频

中文赛事演示材料阶段已完成。根目录新增 `LiteTest-MAS赛事演示.pptx` 与 `LiteTest-MAS演示视频.mp4`：PPTX 为十页、16:9、可编辑 Open XML 文稿并含中文讲者备注；MP4 为同一公开内容生成的 1280×720、10 fps、445 帧无声演示视频。PowerPoint 实际渲染和 OpenCV 解码均通过，页面无明显截断或空白。PPTX SHA-256 为 `de41da992847812cc796af8a1e5ef1da0029b551ad675bc1ded75e5af693f427`，MP4 SHA-256 为 `ab890e515f5b7a48f73909d276c8af8bb04778d2d95b62fd8d0febcd88efbc3c`。

Windows 在 `6676ed280d2aebe4e1b8bb9d0130a536e9c60537` 通过材料专项 `7 passed`、全量 `113 passed`；openEuler 同一 SHA 通过专项 `7 passed`、全量 `112 passed, 1 skipped`。交付审计根目录类别已满足 7/8，严格结果仍为 `valid=false`，唯一缺口是需由真实参赛主体提供和签署的参赛承诺书。演示材料不含学校、人员、单位、private tests、candidate code、raw response、凭据或绝对路径；未使用 Git LFS。M9/M9.1 正式结果和既有标签未修改。

## 全量 Markdown 中文化与路径脱敏

全量 Markdown 中文化与路径脱敏阶段已完成。`AGENTS.md`、README、数据目录 README、核心设计/部署/安全/结果文档、M9 readiness 报告均已改为中文正文；`docs/STATUS.md` 中 14 处旧 openEuler 主目录前缀已替换为 `<openEuler 工作目录>/`，实验数值、SHA、日志标识和结论未改写。交付审计现显示 44/44 tracked Markdown 通过、Markdown 缺口为 0、指定中文文档缺失为 0。

Windows 在 `8a6ada8ec56bcd44ecc10f6632db10937ce3d177` 通过文档专项 `5 passed`、全量 `111 passed`；openEuler 同一 SHA 通过专项 `5 passed`、全量 `110 passed, 1 skipped`。严格交付审计仍为 `valid=false`，唯一剩余缺口是根目录真实参赛承诺书、演示 PPT、视频或视频下载说明。M9/M9.1 正式结果、冻结 SHA、Dashboard 与 `v1.0.0-experiment` 均未修改。

## 中文核心文档补齐

中文核心文档补齐阶段已完成。已新增项目总体设计、关联连续任务、安全 Sandbox、Windows/openEuler 部署、复现、结果统计、演示、故障排查、匿名化提交检查和最终技术报告；M9 补充分析报告已修正为 `reports/m9/赛题指标补充分析.md`，内容未改写。`README.md` 已增加中文项目入口。文档只引用公开 Spec、公开聚合和已验收命令，不暴露 private tests、candidate code、raw response、凭据或模型绝对路径。

Windows 在 `c549cb08d5f2c53595c516b05b502877af5a4f54` 通过文档专项 `5 passed`、全量 `111 passed`；openEuler 同一 SHA 通过专项 `5 passed`、全量 `110 passed, 1 skipped`。交付审计的指定中文文档缺失数已从 12 降为 0，根目录交付类别满足数从 2 增为 5；严格审计仍为 `valid=false`，因为仍有英文存量 Markdown、`docs/STATUS.md` 的历史个人路径记录，以及真实承诺书、PPT、视频或视频下载说明未交付。M9/M9.1 正式结果、冻结 SHA、Dashboard 和 `v1.0.0-experiment` 均未修改。

## 中文 Markdown 与赛事交付物审计

中文 Markdown 与最终赛事交付物审计阶段已完成。`scripts/audit_competition_delivery.py` 对 tracked Markdown 执行严格 UTF-8、中文正文、代码围栏、相对链接、个人绝对路径和凭据形态检查，并核对总流程要求的中文文档、根目录交付类别和受保护修订。审计报告见 `reports/赛事中文文档与交付物审计报告.md`。

审计器在 Windows 与 openEuler 同一 SHA `2fd876f50ba02a9c158098dc5e2c3ea62c178f7e` 均通过专项 `4 passed`；全量测试分别为 `110 passed` 和 `109 passed, 1 skipped`。严格模式如实返回 `valid=false` 与退出码 1，`--allow-incomplete` 返回 0 仅表示审计命令成功执行，不改变交付不完整的结论。当前 33 份 tracked Markdown 中 12 份通过、21 份存在中文或路径缺口；20 份指定中文文档中缺失 12 份，根目录交付类别仅满足 README 和完整源码。承诺书、演示 PPT、视频或下载说明、最终技术报告及部分中文设计/部署文档仍缺失。M9/M9.1 正式结果、冻结 SHA 和 `v1.0.0-experiment` 未修改。

## 赛事 Dashboard 中文页面验收

独立赛事 Dashboard 页面子任务已完成双平台验收。`scripts/build_competition_dashboard.py` 仅从 M9/M9.1 公开聚合产物生成离线 `data.json` 与 `index.html`，页面提供中文实验切换、概览、数据集、任务组和 Seed 视图，以及 Strict Verifier、freeze SHA、Spec hash 与通信、模型、StateVector、Memory、质量和延迟指标。动态内容使用安全 DOM API，缺失指标保持 `unavailable`，未读取私有候选、原始响应、隐藏测试或绝对路径。

为消除 Windows CRLF 与 openEuler LF 的文件哈希差异，构建器改为显式写入 UTF-8 字节和 LF。Windows 在 `57eb8a4b45ff2df0c58101057c80bc7ec24168e1` 通过 Dashboard 专项 `6 passed`、全量 `106 passed`；openEuler 同一 SHA 通过专项 `6 passed`、全量 `105 passed, 1 skipped`。两端真实构建仅包含 `data.json` 与 `index.html`，均为 UTF-8、无 CRLF 和禁止字段；字节 SHA 分别为 `a82d349fa12f2a4d7a8ba286cd36e07f091fa1ba666749b05fe2918c442c6f69` 与 `5475403d7c5b6874f064f6ce582ccf47bc8dacfe4604b04c4c61643c5c812b24`。M9/M9.1 正式结果、冻结 SHA、旧 M10 Dashboard 与 `v1.0.0-experiment` 均未修改。

## Current stage

赛事 Dashboard 中文页面子任务已完成实现与双平台验收：独立 `build_competition_dashboard.py` 从 M9/M9.1 公开聚合产物生成离线 `data.json` 与 `index.html`。页面提供实验、视图、实验组、数据集/任务组/Seed 筛选，展示 Strict Verifier、freeze SHA、Spec hash 和公开指标；缺失指标保持 `unavailable`。旧 M10 Dashboard 构建器和冻结交付物未修改。

M9.1 P9.18 已完成有效正式运行公开聚合产物的回传、完整性校验、公开字段审计和中文补充报告。归档 SHA-256 为 `24bc21fca5517e69d3d3610872c7d1c7d2fd974a7cd0115de1ad5e77a8e07aa9`，聚合 SHA 为 `7745118aa03152d7e1656fd3765acba2ed451303f9a6ad184fc1eb0c26194ab0`。导入的 240 条 final records 对应 freeze `c79fd4826627bf61faf5d90540a014d243a59edd` 与 Spec SHA `3ad520c75bb66e8a4617daa64d6824183cbeaa5a1e1cb01dcd50035f145231f6`；Strict Verifier 为 `valid=true`，公开禁止字段扫描为 0。Windows 专项/全量测试和 openEuler 专项/全量测试均已通过；两端 SHA 均为 `a7089ef8550121206463af9bb6f2e51f9ec6c6ca`。M9 原始结果、冻结提交、Dashboard 和 `v1.0.0-experiment` 未改动。下一步必须在独立任务中审计 P9.18 结论与后续交付路线，不得直接启动新实验。

M9.1 赛题对齐强化的 P1（赛题需求与证据矩阵）已完成 Windows 与 openEuler 验收。该阶段只审计代码、测试和 M9 公开数据，未调用真实模型，未修改 M9 正式运行、冻结提交、公开聚合、Dashboard 或发布标签。M9 的唯一有效正式基线仍为 freeze SHA `cc7aac0417afb6acab47baaf7449459692fa9444`；P1 验收时 strict verifier 仍返回 240 条 final records、零错误和零重复。

M10 is complete. The accepted formal baseline remains freeze SHA `cc7aac0417afb6acab47baaf7449459692fa9444`, recording corrected Runner implementation SHA `aeddd07c1dabb1ef18df7eac6a3c6d94866fa3e`. The offline delivery, security audit, documentation, and independent openEuler reproduction were accepted on 2026-07-13.

## Completed

- M1 minimum A01 Text/Protocol mock closed loop.
- M2.0 local MBPP-Sanitized offline importer, management documents, Windows/openEuler acceptance.
- M2.1 human-approved MBPP selection manifest: two ordered groups of five tasks, ten tasks total.
- M2.2 deterministic Mock-Agent sequence runner for the fixed manifest. Text and Protocol each complete two isolated sequences of five rounds, ten rounds per mode.
- M2.3 HumanEval+ v0.1.10 local import: 164/164 records convert with zero errors on Windows and openEuler. Agent-visible context excludes canonical solutions, reference implementations, official tests, contracts, and test inputs.
- M2.4 delegated technical review generated 164 safe candidates, three double-group review schemes, and a fixed two-group selection with ten unique tasks. The manifests contain only public metadata and no hidden evaluation fields.
- M2.5 used the shared deterministic Runner for MBPP-Sanitized Text/Protocol and HumanEval+ Text/Protocol. Each of the four combinations completed 10/10 rounds with zero failures and skips on Windows and openEuler; no formal performance claim is made.
- M3 strict evaluation discovered all four Mock combinations and produced JSON, CSV, and Markdown aggregates. Windows and openEuler evaluation input hash `3b0e32b25ff312f77fb85408dd069bf29bcd556c3255b0d584b4309bb0034215` and deterministic evaluation hash `acbc2de8c44feb0dad4d2b5cc9b4fd5177277f09ac0ddca443d032261ffcb42d` match after POSIX path normalization. Actual/estimated tokens, timing, memory, SharedMemory, and StateVector remain explicitly unavailable.
- M4 added deterministic MockLLMBackend and standard-library OpenAI-compatible Backend abstractions. Windows/openEuler backend tests `3 passed` and full tests `32 passed`; OpenAI-compatible dry-run redacted the placeholder key and made no network request.
- M5 added a local-only Transformers OpenAI-compatible service for Windows, plus a safe real-LLM validation runner. Windows hosted public model name `local-llama31-8b-instruct` at `172.24.64.1:8000`; openEuler used only HTTP and did not load model weights. `/health`, curl chat, and an `OpenAICompatibleBackend` request succeeded. The fixed MBPP first task and HumanEval+ first task pilot both succeeded (2/2); the first approved group of each dataset completed in fixed order (10/10, failed 0, skipped 0). Records are `real_llm_pilot` with conclusion scope `integration_and_runtime_validation_only`, not a formal ablation.
- M6 added bounded in-process FIFO SharedMemory with explicit disabled state, dataset/group/seed instance scope, byte and record limits, stable trace serialization, reset, metrics, and prohibited-content rejection. Revalidated openEuler pilot completed 2/2 and fixed MBPP group 5/5; group trace recorded 5 writes, 4 hits, and 10 reuse references. Scope is `real_llm_memory_pilot`, not a formal ablation.
- M7 added a schema-validated StateVector with fixed enums, stable JSON, 512-byte cap, prohibited-content rejection, and optional real Runner metrics. openEuler HumanEval+ pilot 1/1 and fixed group 5/5 succeeded with 5 valid vectors (1685 bytes) and no invalid vectors; scope is `real_llm_state_pilot`.
- M8 added a fixed candidate-code extractor and isolated `python -I` subprocess evaluator with timeout and bounded output accounting. Synthetic normal, syntax-error, and infinite-loop fixtures passed on both platforms. It is explicitly a restricted subprocess sandbox, not a container security boundary.
- M9 Readiness Gate added a public-only candidate-code prompt, frozen parser `candidate_parser_v1`, and private official-test subprocess path. The real two-task pilot and fixed ten-task preflight produced final records with official metrics available for every task. All ten preflight candidates parsed but failed official tests; this is honestly recorded as model quality failure, not infrastructure completion. Public results passed leakage scan.
- M9 Readiness v2 reran after private adapter semantic fixes. The old readiness remains retained but invalidated. The v2 pilot/preflight produced 12 final records, all parse-success and official-metric-available; private official tests were 23/24 passed and task success was 11/12, with one official-test failure. This is still not formal M9.
- M9 P2 completed the strict public-run verifier. It derives the fixed 240-task plan, or a selected 10-task combination, only from a validated Spec; validates composite task identity, plan order and G1-G4 mode mapping, complete public schema, public inventory checksums, identity fields, forbidden fields, and a full-run completion marker. P2 acceptance uses only synthetic public records and the fake Spec, makes no model call, and reads no private tests. Windows M9 tests and the full test suite passed. On openEuler 24.03-LTS-SP3 / Python 3.11.6 at `2208c3d36e8210eff7c6dcf862250960840e6f9e`, M9 tests were `7 passed` and the full repository suite was `47 passed, 1 skipped`; `git diff --check` passed. The openEuler log is `<openEuler 工作目录>/LiteTest-MAS/runs/validation/m9_p2_verifier_openeuler-20260712-092336.log`.
- M9 P3 completed at implementation SHA `d2337d48b835aeb1dba18853d1bb09f121636c27`. Runner recovery now preserves running public metadata and historical attempts, increments `resume_count`, and skips backend calls for final records. The independent canary runner/verifier uses result scope `m9_runner_canary` and never creates a formal completion marker. Windows fake canary and full tests passed. On openEuler, fake canary verification passed; `/health`, `/v1/models`, and an OpenAI-compatible warmup passed; fixed MBPP G1 (`mbpp_sanitized:591`) and HumanEval+ G4 (`humaneval_plus:HumanEval/27`) real canaries both parsed successfully, completed successfully, and passed canary verification with leakage count 0. The openEuler full suite was `50 passed, 1 skipped`, and `git diff --check` passed. The final validation log is `<openEuler 工作目录>/LiteTest-MAS/runs/validation/m9_p3_runner_openeuler-20260712-095208.log`. These are runner integration canaries, not formal M9 results.
- M9 formal Spec was generated at `experiments/m9_experiment_spec.json` with 240 unique public task identities and task-plan SHA `961e83ea1abc56d762728ea6f25a5d3d07f5de7d54a98077a30068af0ff053b5`. It fixes G1-G4, seeds 42/43/44, execution order, `local-llama31-8b-instruct` over OpenAI-compatible HTTP, temperature 0, max tokens 256, timeout 300 seconds, retry 1, concurrency 1, component versions, FIFO memory limits, and bootstrap seed/resamples. Windows and openEuler strict dry-runs both reported `planned=240`, `duplicates=0`, and no model call. The openEuler dry-run log is `<openEuler 工作目录>/LiteTest-MAS/runs/validation/m9_spec_dry_run_openeuler-20260712-100406.log`, with `8 passed` targeted tests. The freeze commit is `6c093306ce9c8e48d051fa6371ea6e3e056a35cc`; the Spec does not include that SHA.
- The pre-`5d8b909` M9 freeze is invalidated: the full Runner path did not execute selected tasks and G2-G4 did not apply their actual communication/state/memory paths. The corrected Runner executes selected combinations sequentially, uses Text for G1, protocol messages for G2, StateVector for G3, and StateVector plus group-scoped FIFO memory for G4. Windows Mock tests passed; openEuler at `5d8b909` completed and strictly verified four 10-task MBPP Mock combinations. The follow-up `aeddd07` makes the G4 canary use the same State/Memory path, but openEuler validation is pending because Windows-to-openEuler SSH timed out after that push.
- The corrected G4 path was revalidated after SSH recovery at `06fd2b216d396d5960cf986e472145847e82f572`: Mock HumanEval+ G4 completed with parse success and valid public leakage scan; real HumanEval+ G4 completed successfully with parse success and leakage count 0. The targeted Runner/P3/Verifier regression command passed on openEuler, with `git diff --check` and a clean worktree. The log is `<openEuler 工作目录>/LiteTest-MAS/runs/validation/m9_corrected_g4_openeuler-20260712-144454.log`. These are acceptance canaries only, not formal experiment results.
- Replacement formal Spec was generated from corrected implementation SHA `aeddd07c1dabb1ef18df7eac6a3c6d94866fa3e` and frozen in commit `cc7aac0417afb6acab47baaf7449459692fa9444`. Its task-plan SHA remains `961e83ea1abc56d762728ea6f25a5d3d07f5de7d54a98077a30068af0ff053b5` and its Spec SHA is `5f85395ccbd8dd1bcb71e23076be42b5250d043be375d40385469e9b2c22a499`. Windows and openEuler strict dry-runs reported `planned=240`, `duplicates=0`, and no model call; the openEuler log is `<openEuler 工作目录>/LiteTest-MAS/runs/validation/m9_replacement_spec_openeuler-20260712-145917.log` with `7 passed` targeted regression tests. The freeze SHA remains outside the Spec.
- M9 formal execution used the replacement freeze on openEuler and produced 240 public final records. Strict verification reported `planned_count=240`, `final_count=240`, no errors, and inventory SHA `052ac73833ce6a91c7b7f3dec657b6fcd4a04959b5561eb5dfd39aa49dfbb10a`; the completion marker matches the frozen Spec and SHA. There were 168 `completed_success` records and 72 `failed_official_tests` records. All 240 parsed successfully, completed private evaluation with official metrics, and had zero infrastructure failures; 72 model-quality failures are retained as results, not reclassified as runner failures. Public recursive leakage scanning covered 242 JSON files and found zero prohibited fields. The openEuler acceptance summary is `<openEuler 工作目录>/m9-runs/m9_formal_ablation_v1/validation/m9_formal_openeuler_acceptance-20260713-0127.json`.
- M9 aggregation and audit used the public-only `scripts/aggregate_m9_results.py` at analysis SHA `9e0961cd590f5d70729ffe49b089d715eb041b70`, with the frozen worktree used read-only to rebuild the fixed plan. On openEuler, `8` aggregation/verifier/spec tests passed and the real 240-record aggregate passed strict verification again. The output is `<openEuler 工作目录>/m9-runs/m9_formal_ablation_v1/analysis/m9_aggregate_9e0961c`; it contains task/group/dataset/seed JSON and CSV, a Markdown report, and 40 paired comparison rows. Bootstrap used the frozen 2,000 resamples, 95% confidence, and seed `20260711`, pairing `(seed, dataset, task_id)`. G1/G2/G3/G4 task success rates were `0.60/0.75/0.75/0.70`; observed paired task-success differences (treatment minus control) were G2-G1 `0.15` (95% CI `0.0333` to `0.2671`), G3-G2 `0.00` (CI `-0.0833` to `0.0833`), G4-G3 `-0.05` (CI `-0.1167` to `0.0000`), and G4-G1 `0.10` (CI `0.0000` to `0.2167`). These are fixed-task, fixed-model results only.
- M10 added a standard-library offline Dashboard builder and delivery audit. The Dashboard reads only public M9 aggregate manifest, group, dataset, seed, and paired-comparison JSON; it embeds sanitized data for offline viewing and excludes task prompts, candidates, private tests, credentials, request IDs, absolute paths, and model paths. An independent openEuler clone at `97eb5012d9e20083233840e898f490fb09db6f32` passed the M10 delivery tests (`3 passed`), built a 240-record Dashboard, and passed the delivery audit with zero errors. Checksums were `fdb7d2de84b89804a5b24d85190c4f6a9285ddcdd32c6752d7754869a86b3f98` for `index.html` and `41483d40d3ee85fb2da0c180e5273457f8c135b8074376a0ac9af3357636ccdd` for `data.json`. The output is `<openEuler 工作目录>/m9-delivery/m10_dashboard_97eb501`.

## M5 validation

- Validation code SHA: `d69f2e63614c9a60e7f4440f21a139b0140aec4a`.
- Windows: full repository tests `34 passed`; local endpoint tests use fake tokenizer/model only. The real local service was loaded from an operator-supplied snapshot path using `local_files_only=True`.
- openEuler 24.03-LTS-SP3 / Python 3.11.6: full repository tests `33 passed, 1 skipped`. The skipped test is explicitly the Windows-only FastAPI endpoint test; openEuler neither installs the local service stack nor loads the 8B model.
- Real request configuration: OpenAI-compatible HTTP, `temperature=0`, seed `42`, `max_tokens=256`, timeout `300` seconds, `max_retries=1`, single concurrency, non-streaming.
- Fixed 10-round result: succeeded `10`, failed `0`, skipped `0`; provider usage prompt/completion/total `1440/2560/4000`; mean/max recorded latency `6.200/6.342` seconds. All ten records had provider usage available.
- Leakage scan across pilot and 10-round public JSON/JSONL records found `0` matches for prohibited evaluation, credential, or absolute-path fields. Runs and validation logs remain Git-ignored.
- openEuler acceptance log: `<openEuler 工作目录>/LiteTest-MAS/runs/validation/m5_openeuler-20260711-074049.log`.

## M2.2 validation

- Windows: sequence-runner tests `7 passed`; full repository tests `25 passed`; Text and Protocol each completed 10/10 rounds with zero failures and skips.
- openEuler 24.03-LTS-SP3 / Python 3.11.6: sequence-runner tests `7 passed`; full repository tests `25 passed`; Text and Protocol each completed 10/10 rounds with zero failures and skips.
- Shared task-plan hash: `e3bdc4b5dd6b7501f09ae1c9848db15dce590e7edff7e7399d06b54fa80ff6a2`.
- Text deterministic result hash: `2ed1095ac8283f29f3d0ff1e0dfe88ef6fb8e702e187f358f9317cf7892afc8f`.
- Protocol deterministic result hash: `329c87684415f67fdabeca9e0ec9cb4e0b7ee9f734cf8ceff522ec51ea936fc2`.
- Runner validation commit: `c275a15cd71e76a52ce9fa551916541f410320b5`; openEuler log: `<openEuler 工作目录>/LiteTest-MAS/runs/validation/m2_2_openeuler-20260711-105126.log`.

## M2.3 validation

- Windows: HumanEval+ strict import 164/164 with zero errors; importer tests `2 passed`; full repository tests `27 passed`.
- openEuler 24.03-LTS-SP3 / Python 3.11.6 reproduced strict import 164/164 with zero errors, importer tests `2 passed`, full repository tests `27 passed`, and `git diff --check` passed.
- openEuler log: `<openEuler 工作目录>/LiteTest-MAS/runs/validation/m2_3_openeuler-20260711-110801.log`.

## Boundaries still not completed

- No planned milestone remains.

## Current unique next step

P1 已验收。当时的唯一下一步是 P2：基于既有 240 条 M9 公开记录进行无模型调用的指标补充聚合。

Maintain the tagged release; any future experiment or feature work requires a separately approved milestone.

## M9.1 P2 验收记录

P2 已完成。补充聚合脚本只读取 M9 正式运行的公开 `public/` 记录和公开聚合字段，没有调用真实 LLM，也没有读取或修改 private attempts、candidate code、raw responses、hidden tests、M9 原始运行目录、Dashboard 或发布标签。

本阶段生成了 `reports/m9/` 下的通信层、状态效率、记忆复用、数据集任务组、seed 一致性和质量开销 CSV，以及中文补充分析报告。原始公开字段可以支持的任务成功率、official-test、解析、Sandbox、总 Token、StateVector 已重新聚合；通信 Token 分层、Protocol 字节、握手、重复上下文、StateVector 等价文本与编解码耗时、Memory 门控和有效复用、总墙钟时间等无法从 M9 公开 schema 恢复的字段均保持 `unavailable`，未以零值或推测值替代。

Windows 验收：P2 专项测试 `3 passed`，全量测试 `66 passed`，`git diff --check` 通过。openEuler 24.03-LTS-SP3 验收：P2 专项测试 `3 passed`，全量测试 `65 passed, 1 skipped`，`git diff --check` 通过；跳过项为既有 Windows-only 测试。两端代码 SHA 均为 `f6ea9aad97ec9e3dd2c8eb094a6d421a2a615785`。正式 M9 freeze SHA `cc7aac0417afb6acab47baaf7449459692fa9444` 与 `v1.0.0-experiment` 未改变。

P2 验收通过。唯一下一步是 P3：按正式 manifest 对 MBPP 与 HumanEval+ 的数据集、关联任务组和失败分布进行公开字段分析；P3 开始前仍不得实现 Protocol V2、StateVector V2、SharedMemory V2 或运行 M9.1 正式实验。

## M9.1 P3 验收记录

P3 已完成。新增 `scripts/analyze_m9_task_groups.py`，从正式 `experiments/m9_experiment_spec.json` 读取真实 `dataset`、`group_id`、`task_id` 和 manifest 顺序，从 P2 已生成的公开 CSV 读取 dataset×G1-G4 指标及 G4 Memory 明细，生成 `docs/关联连续任务设计说明.md`。该历史后处理脚本不读取私有运行记录、不发起模型调用，也不修改 M9 数据。

报告覆盖 MBPP 与 HumanEval+ 的每个实验组、任务成功率、official-test 通过率、总 Token、provider latency、StateVector 次数和字节、模型质量失败与基础设施失败。两类数据集各有两个真实关联组，每组 5 个真实 task ID；连续任务顺序、Memory reset 边界和 G4 可确认的 hit/reuse task ID 均由 manifest 或公开明细生成。accept、reject、abstain、注入 Token 和 effective reuse 未被推测，继续标记为 `unavailable`。

Windows P3 专项测试 `2 passed`，全量测试 `68 passed`，`git diff --check` 通过。openEuler P3 专项测试 `2 passed`，全量测试 `67 passed, 1 skipped`，`git diff --check` 通过；两端当前 SHA 均为 `3ec3a88d3c2d6d66d95394895a5023a81d122356`，openEuler 工作区干净。P3 仍未进入 P4、Protocol V2、StateVector V2、SharedMemory V2 或 M9.1 正式实验。

P3 验收通过。唯一下一步是 P4：基于公开 task-level 记录开展 seed 相关性与 task-cluster Bootstrap 敏感性分析，固定 `bootstrap_seed=20260711` 和 `bootstrap_resamples=2000`。

## M9.1 P4 验收记录

P4 已完成。`scripts/analyze_m9_seed_sensitivity.py` 只读取正式 M9 的 `public/tasks` 和既有公开普通配对比较文件，新增 `seed_correlation_summary.csv`、`task_cluster_bootstrap.csv`、`seed_sensitivity_manifest.json` 与中文 `reports/m9/随机种子相关性分析.md`。它没有修改 M9 原始聚合、正式记录、冻结 SHA、Dashboard 或发布标签，也没有调用真实 LLM。

在所有 dataset×G1-G4 单元中，三个 seed 的 candidate SHA、任务成功状态、official-test 全通过状态和总 Token 完全重复率均为 `1.0`。因此 task-cluster Bootstrap 使用 `dataset + task_id` 作为重采样单位，每个聚类包含 3 个 seed。普通 CI 保留不替换；任务成功率的聚类 CI 分别为 G2-G1 `[-0.05, 0.35]`、G3-G2 `[-0.15, 0.15]`、G4-G3 `[-0.15, 0.0]`、G4-G1 `[-0.1, 0.3]`。它们相对普通 CI 更宽，说明本次 temperature=0 运行的三 seed 高度相关，普通 CI 的独立观测解释应保持谨慎。

Windows P4 专项测试 `2 passed`，全量测试 `70 passed`，`git diff --check` 通过。openEuler P4 专项测试 `2 passed`，全量测试 `69 passed, 1 skipped`，`git diff --check` 通过，工作区干净。P4 未进入 Protocol V2、StateVector V2、SharedMemory V2 或 M9.1 正式实验。

P4 验收通过。唯一下一步是 P5：在独立模块中实现 `compact_protocol_v2`，并使用合成 fixtures 与 Mock Backend 完成单元测试；不得修改 `protocol_v1` 语义或运行 M9.1 正式实验。

## M9.1 P5 验收记录

P5 已完成。新增独立 `protocol/compact_v2.py`、`capability_registry.py`、`reference_registry.py` 和 `protocol_metrics.py`，以及中文设计文档 `docs/结构化通信协议设计.md`。V2 支持一次握手、能力发现与协议映射、task/reference registry、状态和记忆 ID、稳定序列化、默认字段省略、版本拒绝和通信字节统计；未修改 `protocol_v1`、`ProtocolAdapter`、Text Mode 或 M9 Runner。

Windows P5 专项测试 `6 passed`，全量测试 `73 passed`，`git diff --check` 通过。openEuler P5 专项测试 `6 passed`，全量测试 `72 passed, 1 skipped`，`git diff --check` 通过。两端代码 SHA 为 `a2ca0edc09117e3b9f5192426f4c1f57790a1de0`，openEuler 工作区干净。测试使用合成 fixtures，未调用真实 LLM、未运行 M9.1 正式实验；私有字段拒绝测试通过。

P5 验收通过。唯一下一步是 P6：实现独立 `state_vector_v2`，以确定性 bytes 替代重复文本状态，并先完成合成 fixtures 的跨平台测试。

## M9.1 P6 验收记录

P6 已完成。新增独立 `state/vector_v2.py` 和中文设计文档 `docs/非文本状态传递设计.md`。V2 使用标准库 `struct`、网络字节序和固定 33 字节布局，包含版本、phase、source/target role、progress、artifact flags、error、retry、confidence、state reference 和 memory reference count；支持生成、编码、传递、校验、解码、等价文本字节数和压缩率计算。现有 `state/vector.py` V1 未修改。

Windows P6 专项测试 `4 passed`，全量测试 `76 passed`，`git diff --check` 通过。openEuler P6 专项测试 `4 passed`，全量测试 `75 passed, 1 skipped`，`git diff --check` 通过。两端代码 SHA 为 `af8999a`，openEuler 工作区干净。P6 当时仅使用合成 fixtures；其后续版本已接入 M9.1 冻结实验。本阶段没有运行新的正式实验。

P6 验收通过。唯一下一步是 P7：实现独立 `gated_shared_memory_v2`，加入成功门控、隔离、阈值、top_k、预算和 abstain，并先完成合成测试。

## M9.1 P7 验收记录

P7 已完成。新增独立 `memory/gated_shared_memory_v2.py` 和中文设计文档 `docs/共享记忆设计与门控策略.md`。V2 支持完整记忆元数据、success-only 默认门控、失败经验标记、dataset/task_group/seed/experiment 隔离、轻量相关性评分、固定 `top_k`、relevance/confidence threshold、token budget、主动 abstain、reuse/effective reuse、eviction 和敏感字段拒绝；现有 `memory/shared_memory.py` V1 未修改。

Windows P7 专项测试 `5 passed`，全量测试 `79 passed`，`git diff --check` 通过。openEuler P7 专项测试 `5 passed`，全量测试 `78 passed, 1 skipped`，`git diff --check` 通过。两端代码 SHA 为 `c5b971e`，openEuler 工作区干净。P7 当时仅使用合成 fixtures；其后续版本已接入 M9.1 冻结实验。本阶段没有运行新的正式实验。

P7 验收通过。唯一下一步是 P8：补充真实多 Agent 逻辑角色与协作链证据，并说明逻辑角色和 LLM 调用次数的区别；不得虚构独立 Agent。

## M9.1 P8 验收记录

P8 已完成。新增 `agents/collaboration.py`，并在既有 Runtime 生成 `agent_collaboration.json`，记录 `role_id`、`capability_id`、`action`、`input_reference`、`output_reference`、`started_at`、`completed_at` 和 `status`。证据覆盖 Planner、Retriever/Memory、TestGen、Executor 和 Summarizer 五类逻辑职责；未知 sender 会显式标记为 `unmapped`，不会被虚构成 Agent。

文档明确：当前 MemoryAgent 是确定性上下文存储，并非独立 LLM Retriever；逻辑角色事件不等于 LLM 调用次数。M10 Dashboard 属于冻结发布产物，本阶段未覆盖或改写，只保留新增角色 JSON 和中文流程文档。

Windows P8 专项测试 `5 passed`，全量测试 `81 passed`，`git diff --check` 通过。openEuler P8 专项测试 `5 passed`，全量测试 `80 passed, 1 skipped`，`git diff --check` 通过。两端代码 SHA 为 `a2b92a2`，openEuler 工作区干净。

P8 验收通过。唯一下一步是 P9：生成独立 M9.1 Spec 并完成正式运行前的测试、canary、泄漏和冻结门槛；不得把 M9 结果复制为 M9.1 结果。

## M9.1 P9.1 Spec 验收记录

P9.1 已完成。新增 `experiments/m9_1/spec.json`、Spec 生成脚本和中文说明。Spec 使用真实 M9 manifest 的 240 个公开 task ID 和固定顺序，映射为独立 S1-S4，固定 `result_scope=supplementary_competition_alignment_ablation`、`conclusion_scope=fixed_task_fixed_model_supplementary_analysis`，并声明 CompactProtocol V2、StateVector V2 和 GatedSharedMemory V2。

M9.1 Spec 保留 M9 的模型、数据集、任务、seed、temperature、timeout、retry、max_tokens、Parser、Sandbox 和评测边界；正式规模为 240 条。当前 Spec 的 `implementation_git_sha` 固定为 P8 完成 SHA，Spec 提交 SHA 为 `45ad79b`；这不是正式实验 freeze SHA。M9 原 Spec、M9 结果、Dashboard 和 `v1.0.0-experiment` 未修改。

Windows P9.1 Spec 专项测试 `3 passed`，全量测试 `83 passed`，`git diff --check` 通过。openEuler Spec 专项测试 `3 passed`，M9 Spec 回归通过，全量测试 `82 passed, 1 skipped`，`git diff --check` 通过，工作区干净。尚未调用真实 LLM，尚未运行 M9.1 canary 或正式实验。

P9.1 验收通过。唯一下一步是 P9.2：在独立 M9.1 Runner/Verifier 门槛上完成 fake canary、两项真实 canary、public leakage=0 和 freeze SHA 校验；未通过前不得启动 240 条正式运行。

## M9.1 P9.2 Preflight 验收记录

## M9.1 P9.3 S 组 Runner 语义记录

## M9.1 P9.4 真实 Canary 记录

## M9.1 P9.5 Canary 审计与 Freeze 记录

P9.5 已完成。新增 `scripts/audit_m9_1_canary.py`，在 openEuler 对两条 `m9_1_real_canary` 公开 JSON 完成字段、scope、绝对路径、凭据和敏感字段审计：`valid=true`、`record_count=2`、错误数为 0。两项 `task_success=false` 仍被保留，`infrastructure_failure` 未由 canary 记录推断，保持 `unavailable`。

M9.1 Spec 的 `implementation_git_sha` 已校正为真实 V2 canary 运行链提交 `0c1782e705e261a91748cee59aa06a9922fb70f6`。包含 Spec 校正、canary 审计代码并已在 openEuler 完成审计的 freeze 候选 SHA 为 `e5f3777`；freeze SHA 不写入 Spec 自身，正式运行必须明确 checkout 该 SHA。

Windows P9.5 审计专项测试 `2 passed`，Spec/preflight 测试 `4 passed`，`git diff --check` 通过。openEuler 审计专项测试 `4 passed`，真实 canary 审计 `valid=true`，`git diff --check` 通过，工作区干净。正式 240 条 M9.1 运行尚未启动。

P9.5 验收通过。唯一下一步是 P9.6：在 freeze SHA `e5f3777` 上完成正式运行前最终门槛复核，然后才可启动 S1-S4 的 240 条 M9.1 正式实验。

## M9.1 P9.6 最终运行前门槛

## M9.1 P9.7 启动安全检查

P9.7 未启动正式实验。无模型 dry-run 已确认 Spec 计划为 `240` 条、scope 为 `supplementary_competition_alignment_ablation`、实验组为 S1-S4；openEuler 当前不存在 `runs/m9_1/completion.json`。

检查 freeze `e5f3777` 发现独立 Runner 当前只有单项 `execute_canary`，尚未实现 240 条批量执行、Checkpoint/Resume、逐条失败继续、Strict Verifier 和正式 completion marker。直接运行会产生不符合 M9.1 验收定义的结果，因此本阶段主动停止，未调用模型、未写入正式 runs、未复制 M9 结果。

P9.7 启动检查未通过，但原因已明确且可修复。唯一下一步是 P9.7a：补齐独立 M9.1 批量 Runner、Checkpoint/Resume、Strict Verifier 和正式 completion marker，再重新执行启动门槛。

## M9.1 P9.7a 批量 Runner 框架

P9.7a 已完成独立批量框架：`experiments/m9_1_runner.py` 新增 `run_batch`、稳定 checkpoint key、resume 跳过和逐任务异常记录；`scripts/run_m9_1_experiment.py` 默认 dry-run，正式执行必须显式指定 `--freeze-git-sha e5f3777`。Windows/openEuler dry-run 都返回 `planned=240`、`completed=0`，未调用模型。

Windows P9.7a 全量测试 `89 passed`，openEuler P9.7a 全量测试 `88 passed, 1 skipped`，`git diff --check` 通过。当前框架尚未实现正式公开结果目录、M9.1 Strict Verifier 和 completion marker；因此仍不得执行 240 条正式实验。

P9.7a 部分验收通过。唯一下一步是 P9.7b：定义 M9.1 公共结果 schema、Strict Verifier 和 completion marker，并以合成记录验证 Checkpoint/Resume 与逐条失败继续。

## M9.1 P9.7c 公共结果协议接通

P9.7c 已完成。批量 Runner 现在将每条公开结果写入独立 `public/tasks/`，包含 S 组配置、result scope、freeze SHA、implementation SHA、final status 和公开质量字段；240 条均完成后才由 M9.1 Strict Verifier 写入 completion marker。合成 240 条记录、缺失/重复拒绝、checkpoint/resume 和 dry-run 均通过测试。

Windows P9.7c 全量测试 `91 passed`，openEuler P9.7c 全量测试 `90 passed, 1 skipped`，`git diff --check` 通过。该运行代码提交为 `017c2fb`，因此旧 freeze `e5f3777` 不再包含完整正式 Runner/Verifier，已不适用于 M9.1 正式运行；M9 不受影响，正式 M9.1 仍未启动。

P9.7c 验收通过。唯一下一步是 P9.8：从完整 Runner/Verifier 实现生成新的 M9.1 Spec、重新冻结并重新执行运行前门槛；旧 freeze 不得用于正式实验。

P9.6 已完成。Spec Verifier 返回 `valid=true`，任务计划为 240 条且 S1-S4 identity 唯一；freeze 候选 `e5f3777` 存在，M9.1 Spec 的 implementation SHA 与 V2 canary 运行链一致。当前 HEAD 相对 freeze 候选只增加 `docs/STATUS.md` 和 `docs/DECISIONS.md`，没有改变 M9.1 运行代码或 Spec；正式运行必须 checkout `e5f3777`。

M9 `v1.0.0-experiment` 标签和正式结果未改变。Windows/openEuler 的 P9.4 全量回归分别为 `86 passed`、`85 passed, 1 skipped`；P9.5 openEuler canary 审计为 `valid=true`、2 条记录、泄漏错误 0。P9.6 未调用模型，未创建 M9.1 正式完成标记。

P9.6 验收通过。唯一下一步是 P9.7：在 freeze SHA `e5f3777` 上启动并完成 M9.1 S1-S4 的 240 条正式实验，使用独立 `runs/m9_1/`，不得覆盖 M9 运行目录或结果。

P9.4 已接入真实 Backend canary 运行链：S1 保持 Text，S2 使用 CompactProtocol V2，S3 增加 StateVector V2，S4 增加 GatedSharedMemory V2；输出范围独立为 `m9_1_real_canary`，运行目录为被 Git 忽略的 `runs/m9_1_canary`，未创建正式完成标记。

已执行两项真实 canary：S2 + MBPP `mbpp_sanitized:591`，S4 + HumanEval+ `humaneval_plus:HumanEval/27`。两项都完成了 Backend 请求和私有评测流程，但 `task_success=false`；这是本次固定模型 canary 的真实质量结果，未被改写为基础设施失败或成功。正式 M9.1 仍未启动。

Windows P9.4 全量测试 `86 passed`，openEuler P9.4 全量测试 `85 passed, 1 skipped`，`git diff --check` 通过，两端当前 SHA 为 `0c1782e`。P9.4 尚未完成独立 canary 记录的最终 leakage 扫描、freeze SHA 绑定和两项 canary 的正式验收报告。唯一下一步是 P9.5：完成真实 canary 公开字段/泄漏审计、freeze SHA 校验和正式运行前最终门槛。

P9.3 已完成 S1-S4 计划和配置语义的独立实现：新增 `experiments/m9_1_runner.py`、`scripts/run_m9_1_canary.py` 和对应测试。Runner 不复用 M9 的 G1-G4 group 配置；S1-S4 的 component、mode、StateVector 和 Memory 开关均从 M9.1 Spec 读取。S2 Mock canary 在 Windows/openEuler 均输出 `result_scope=m9_1_runner_canary`、`component=compact_protocol_v2` 和 `model_call=false`。

Windows P9.3 专项测试 `3 passed`，全量测试 `86 passed`，`git diff --check` 通过。openEuler P9.3 专项测试 `3 passed`，全量测试 `85 passed, 1 skipped`，`git diff --check` 通过，工作区干净。当前提交 SHA 为 `06b1c4f`。

本阶段只完成 S 组计划/配置和 Mock canary 语义，未调用真实模型，未完成两项真实 canary，未声明 public leakage=0 或 freeze SHA 正式运行门槛通过。唯一下一步是 P9.4：接入真实 Backend、V2 Prompt/Protocol/State/Memory 运行路径并完成两项真实 canary。

P9.2 的独立 Spec Verifier 和 fake canary 门槛已完成。新增 `scripts/verify_m9_1_spec.py` 与 `scripts/run_m9_1_fake_canary.py`，校验 S1-S4、240 条计划、唯一 task identity、plan index、公开泄漏字段、独立 result scope 和 fake scope；fake canary 不调用模型，也不能冒充正式 supplementary 结果。

Windows P9.2 专项测试 `4 passed`，全量测试 `85 passed`，`git diff --check` 通过。openEuler P9.2 专项测试 `4 passed`，全量测试 `84 passed, 1 skipped`，`git diff --check` 通过，工作区干净。当前提交 SHA 为 `ed160a2`。

真实 canary 尚未执行，public leakage=0 与 freeze SHA 运行门槛尚未宣称通过；原因是现有 M9 Runner 的 group 语义固定为 G1-G4，尚不能安全执行 S1-S4。P9.2 Preflight 部分验收通过。唯一下一步是 P9.3：实现独立 M9.1 Runner/Verifier 的 S1-S4 执行语义，然后再执行两项真实 canary。

## M9.1 P9.8 批量运行加固

P9.8 已在 Windows 完成批量运行链加固。独立 Runner 现在为每条公开记录写入完整的通信、模型、StateVector、Memory、质量和耗时指标字段：可直接观测的值按实际运行记录，无法由单条公开记录可靠得到的值统一写为 `unavailable`，不以 `0` 或推测替代。基础设施异常仍会写入脱敏的 `failed_infrastructure` 最终记录，批次继续执行；公开记录采用临时文件替换，completion marker 仅在 240 条规范路径记录均存在时写入。

连续任务的 `compact_protocol_v2` 会话按 dataset、任务组、seed 和实验组复用，握手只在该 sequence 的首条任务中发出并计入通信指标；后续任务复用 capability registry。S4 Memory 保持 dataset、任务组、seed 和 experiment ID 隔离，并记录实际的检索、门控、注入和复用计数。CLI 正式运行仍要求显式 `--freeze-git-sha`，且当前 `HEAD` 必须与该 SHA 严格一致。M9 原始结果、`reports/m9`、Dashboard、冻结 SHA `cc7aac0417afb6acab47baaf7449459692fa9444` 和标签 `v1.0.0-experiment` 均未修改；未调用真实模型，未创建 M9.1 freeze，未运行正式 240 条任务。

Windows 专项回归为 `19 passed`，全量测试为 `93 passed`，`git diff --check` 通过。openEuler 在同一实现 SHA `b529dc1177e94526f41bb6049e6d280fcd56b46f` 上通过专项 `19 passed`、全量 `92 passed, 1 skipped` 和 `git diff --check`；由于该机无法解析 `github.com`，代码以 Windows 已验证的 Git bundle 执行 `git pull --ff-only` 同步，未更改 DNS、远程配置或历史。openEuler mock dry-run 返回 `planned=240`、`completed=0`，没有调用模型，也没有生成 completion marker。P9.8 验收通过，旧 freeze `e5f3777` 继续禁止用于 M9.1 正式运行。

唯一下一步是：生成与 P9.8 完整 Runner/Verifier 实现一致的新 M9.1 Spec，完成双平台 Spec/泄漏门槛后创建新的 freeze 候选；不得启动正式 240 条实验。

## M9.1 P9.9 Spec 重建与冻结前门槛

P9.9 已在 Windows 重建独立 `experiments/m9_1/spec.json`，将 `implementation_git_sha` 从过期的 V2 canary 链 SHA 更新为 P9.8 已验收 Runner/Verifier 实现 SHA `b529dc1177e94526f41bb6049e6d280fcd56b46f`。除此之外，M9.1 的 240 条真实公开任务身份与顺序、S1-S4、模型、seed、生成参数、Parser、Sandbox、Memory 阈值、Bootstrap 参数、`result_scope` 和 `conclusion_scope` 均未改变。任务计划 SHA 仍为 `c1b4ef24773480b9cd55ab2f774465a6b32955f62d0c0eefe0e4d5c4bf03db4b`，按确定性 JSON 序列化计算的跨平台 Spec SHA256 为 `fb7d4946fe76a731ae5b44fe626e795345763ddecfc5fa94979eda44051ad81b`。

新增一致性测试保证已提交 Spec 可由固定 M9 公开计划、当前构建器和 Spec 自身声明的 implementation SHA 确定性重建。Windows P9.9 专项测试 `13 passed`、全量测试 `94 passed`，Spec Verifier 返回 `valid=true`、240 条计划、零错误，递归禁用字段检查通过，`git diff --check` 通过。文本扫描命中的 `candidate_codegen_v1` 是公开组件版本值，不是 `candidate_code` 字段或候选代码泄漏。

openEuler 在 Spec 提交 SHA `7c7d0a3faaea4c8404725a78215e3ab30b7b86d9` 上通过专项 `13 passed`、全量 `93 passed, 1 skipped`、Spec Verifier、`git diff --check` 和 mock dry-run。dry-run 返回 `planned=240`、`completed=0`，未生成 completion marker。Windows 与 openEuler 的文件字节 SHA 因 CRLF/LF 不同而不同，因此正式门槛只使用确定性 JSON `spec_hash`；两端均得到 `fb7d4946fe76a731ae5b44fe626e795345763ddecfc5fa94979eda44051ad81b`。P9.9 验收通过，但当前 Spec 提交仍不是 freeze SHA；未创建 freeze 候选、未调用真实模型、未运行正式 240 条实验，旧 freeze `e5f3777` 继续禁止使用。

唯一下一步是：从已验收 Spec 提交创建新的 M9.1 freeze 候选，并在 Windows 与 openEuler 对该候选执行最终只读门槛复核；复核通过前不得启动正式实验。

## M9.1 P9.10 Freeze 候选与最终运行前复核

M9.1 的新 freeze SHA 确定为 `87c44618538cb662567e0f629055cb62adfc5910`。这是包含 fake canary CLI 入口修复、其 subprocess 回归测试和重新绑定 Spec 的非空提交；Spec 中的 `implementation_git_sha` 为 `b3d85113af279a5e94c4876c6326cb85a78d4aab`。当前跨平台确定性 Spec SHA 为 `122504c83ac175799269207eb396027ad6cbe1efd801e8756a902b90809f82c2`，任务计划 SHA 仍为 `c1b4ef24773480b9cd55ab2f774465a6b32955f62d0c0eefe0e4d5c4bf03db4b`。

候选在 Windows detached worktree 上通过全量 `95 passed`、Spec Verifier、fake canary、fake-record 验证、mock dry-run 和 `git diff --check`。首次候选 worktree 缺少 Git 忽略的本地处理数据，导致 19 项文件缺失失败；随后仅对已有本地 JSONL 建立 worktree 文件链接后重跑，未改变源码、Spec 或数据内容。openEuler 同一候选 SHA 上通过全量 `94 passed, 1 skipped`、Spec Verifier、fake canary、fake-record 验证、mock dry-run 和 `git diff --check`。

在 openEuler 候选 worktree 上重新运行两项真实 canary：S2/MBPP `mbpp_sanitized:591` 的 `task_success=true`，S4/HumanEval+ `humaneval_plus:HumanEval/27` 的 `task_success=false`。两条公开记录的审计结果为 `valid=true`、`record_count=2`、`task_success_count=1`、错误数 0；负结果保留，不解释为基础设施失败或性能结论。所有 canary 与 dry-run 均在 Git 忽略目录或 `/tmp` 中运行，未生成正式 completion marker，未覆盖 M9 结果。

P9.10 验收通过。M9 freeze `cc7aac0417afb6acab47baaf7449459692fa9444`、M9 正式结果、Dashboard 和 `v1.0.0-experiment` 未修改。现在允许在 `87c44618538cb662567e0f629055cb62adfc5910` 上启动一次且仅一次的 M9.1 正式 240 条运行；运行中不得调参、换题或改写统计方法。

唯一下一步是：在 openEuler 的 `87c44618538cb662567e0f629055cb62adfc5910` freeze worktree 中执行 M9.1 S1-S4 正式 240 条实验，随后运行 Strict Verifier、公开泄漏审计和只读聚合。

## M9.1 P9.11 正式运行验收失败记录

在 openEuler 的 freeze worktree `87c44618538cb662567e0f629055cb62adfc5910` 中，M9.1 S1-S4 正式 Runner 已执行一次并产生 `planned=240`、`completed=240` 条独立公开记录。Strict Verifier 返回 `valid=true`：任务计划数、最终记录数均为 240，无缺失、无重复，completion marker 与 freeze SHA 和确定性 Spec SHA 一致。对公开 JSON 的递归字段审计未发现 `candidate_code`、`raw_response`、`hidden_reference_tests`、`canonical_solution`、`official_tests`、`expected_output`、凭据或私有回溯字段；M9 原始结果、M9 freeze、Dashboard 和 `v1.0.0-experiment` 未改动。

但运行后只读聚合发现 S1-S4 的通信、StateVector 和 Memory 指标被统一写为 `unavailable`。审计 `experiments/m9_1_runner.py` 确认原因是计量字典均以全量 `metric_defaults()` 初始化，最终 `record` 合并时后续的 StateVector 或 Memory 字典会覆盖先前已经计算出的 Protocol 或 StateVector 数值。这不是可按缺失字段解释的正常观测限制，而是正式 Runner 的计量合并框架错误，导致 M9.1 的核心通信效率、状态压缩和记忆门控研究问题无法由本次记录回答。

因此 P9.11 工程完整性和公开泄漏门槛通过，但指标完整性验收失败；这 240 条产物必须保留供审计，不得删除、篡改或选择性重跑，也不得作为有效 M9.1 正式结果写入报告或发布。当前唯一 freeze `87c4461` 不再可用于有效 M9.1 正式实验。后续修复必须先在合成 fixtures 和 Mock Backend 上验证逐类计量合并、双平台回归和公开 schema，再重新生成 Spec、implementation SHA、freeze SHA、两项真实 canary 和一次新的完整 240 条正式运行；不得从本次失败结果调参、换题或修改统计方法。

P9.11 不允许进入结果聚合、Dashboard、技术报告或发布阶段。唯一下一步是 P9.12：修复独立 M9.1 Runner 的指标合并逻辑，并以合成 fixtures 证明 Protocol、StateVector、Memory 和模型指标不会互相覆盖；修复验收通过前不得再次运行真实模型。

## M9.1 P9.12 指标合并修复

P9.12 修复了 `experiments/m9_1_runner.py` 中的指标合并错误。公开记录仍先由一次 `metric_defaults()` 建立稳定 schema；Protocol、StateVector、SharedMemory 和模型推理四个来源改为从空字典开始，仅写入本来源实际测得的字段，因此后续来源不再以 `unavailable` 覆盖先前已测通信、状态或记忆指标。无法可靠恢复的字段仍保持 `unavailable`，未用 `0` 或推测值替代。

新增 Mock Backend 回归测试完整执行 S4 的公开计量路径，断言通信、StateVector、Memory 和模型用量字段可同时保留。Windows 专项测试为 `7 passed`，全量测试为 `96 passed`，`git diff --check` 通过；本阶段未调用真实模型，未读取或公开 private tests，未改动 M9 正式结果、freeze SHA `cc7aac0417afb6acab47baaf7449459692fa9444`、`reports/m9`、Dashboard 或 `v1.0.0-experiment`。

首次 M9.1 运行所用 freeze `87c4461` 及其 240 条记录仍永久保留为失效计量运行，不能作为有效 M9.1 结果。P9.12 仅完成 Windows 修复验收，尚未完成 openEuler 同步和双平台复核，尚不允许生成新 Spec、freeze、canary 或再次启动正式实验。

唯一下一步是：将 P9.12 修复同步到 openEuler，在不调用真实模型的条件下完成专项、全量和 Mock 公开计量路径验收。

## M9.1 P9.12 双平台验收完成

P9.12 修复提交为 `47c6647254cce1419b3ea0e2438db0039570ceee`。openEuler 主工作树以 Git bundle 执行 `git fetch` 后的 `git merge --ff-only` 同步到该 SHA；同步未接触 `87c4461` 的 freeze worktree、其失效的 240 条运行产物或任何 M9 目录。openEuler 专项测试为 `7 passed`，全量测试为 `95 passed, 1 skipped`，`git diff --check` 通过且工作树干净。专项 S4 Mock 回归覆盖完整公开计量链，断言通信、StateVector、Memory 和模型用量字段均不会保留为 `unavailable`。

Windows 复验结果为专项 `7 passed`、全量 `96 passed`；平台间一项 Windows 专属测试在 openEuler 跳过，属于既有平台差异。P9.12 未调用真实模型，未生成新的 canary、正式记录或 completion marker；没有读取或写出 private tests、候选代码、raw response 或私有回溯。M9 freeze `cc7aac0417afb6acab47baaf7449459692fa9444`、`v1.0.0-experiment`、M9 公开报告和 Dashboard 均未改动。

P9.12 验收通过。唯一下一步是：以已修复 Runner 重新生成 M9.1 Spec，完成双平台无模型门槛后创建新的 implementation/freeze SHA；旧 `87c4461` 及其首次 240 条运行继续禁止作为有效 M9.1 正式结果。

## M9.1 P9.13 Spec 重建与双平台无模型门槛

P9.13 已从固定 M9 公开计划重建 `experiments/m9_1/spec.json`，只将 `implementation_git_sha` 更新为计量修复代码提交 `47c6647254cce1419b3ea0e2438db0039570ceee`。240 条公开任务身份与顺序、S1-S4、模型、数据集、seeds、生成参数、Parser、Sandbox、Memory 门槛、Bootstrap、`result_scope` 和 `conclusion_scope` 均未改变；任务计划 SHA 仍为 `c1b4ef24773480b9cd55ab2f774465a6b32955f62d0c0eefe0e4d5c4bf03db4b`。确定性 Spec SHA256 为 `3ad520c75bb66e8a4617daa64d6824183cbeaa5a1e1cb01dcd50035f145231f6`。

Windows 专项测试为 `10 passed`、全量为 `96 passed`；openEuler 同一提交的专项为 `10 passed`、全量为 `95 passed, 1 skipped`，两端 `git diff --check` 通过且工作树干净。两端提交的 Spec Git blob 均为 `03de55d511c61e405cf4f648b18742f857639714`。Spec Verifier、fake canary 和 mock dry-run 均返回有效，dry-run 仅报告 `planned=240`、`completed=0`，未调用真实模型、未生成 completion marker 或正式结果。

P9.13 验收通过。M9 freeze `cc7aac0417afb6acab47baaf7449459692fa9444`、`v1.0.0-experiment`、M9 运行和公开结果均未改动；旧 M9.1 freeze `87c4461` 及其首次 240 条失效运行继续保留审计。唯一下一步是：从包含该 Spec 的非空提交创建新的 M9.1 freeze 候选，并在 Windows 与 openEuler 对该候选复核全部无模型运行前门槛。

## M9.1 P9.14 计量修复候选 freeze 双平台无模型复核

P9.14 将包含已修复 Runner 和重建 Spec 的非空提交 `c79fd4826627bf61faf5d90540a014d243a59edd` 设为 M9.1 候选 freeze，并在 Windows 与 openEuler 主工作树完成无模型复核。Spec Verifier 在两端均返回 `valid=true`、`task_plan_count=240`；确定性 Spec SHA256 为 `3ad520c75bb66e8a4617daa64d6824183cbeaa5a1e1cb01dcd50035f145231f6`，任务计划 SHA 为 `c1b4ef24773480b9cd55ab2f774465a6b32955f62d0c0eefe0e4d5c4bf03db4b`。

Windows 全量测试为 `97 passed in 115.14s`；openEuler 全量测试为 `96 passed, 1 skipped in 63.55s`，跳过项为既有平台专属测试。两端 fake canary 均返回 `valid=true`，Mock dry-run 均返回 `planned=240`、`completed=0`，并确认未写入 `runs/m9_1/completion.json`。两端 `git diff --check` 通过且工作树保持干净。本阶段未调用真实模型，未生成新的真实 canary、正式 M9.1 记录或 completion marker，也未读取、写入或公开 private tests、候选代码、raw response 或私有回溯。

P9.14 仅证明候选 freeze 在双平台满足无模型运行前门槛。M9 freeze `cc7aac0417afb6acab47baaf7449459692fa9444`、`v1.0.0-experiment`、M9 公开报告、Dashboard，以及旧 M9.1 freeze `87c4461` 的失效 240 条审计产物均未改动。候选 freeze 尚未完成真实 canary 前的冻结复核，故不得启动 240 条正式实验。

唯一下一步是：在候选 freeze `c79fd4826627bf61faf5d90540a014d243a59edd` 上创建独立 worktree，完成两项真实 canary 前的冻结复核。

## M9.1 P9.15 候选 freeze 独立 worktree 复核

P9.15 在 Windows 的 `H:\OA\LiteTest-MAS-m9_1-freeze-c79` 与 openEuler 的 `<openEuler 工作目录>/LiteTest-MAS-m9_1-freeze-c79` 创建 detached worktree，两端均固定为候选 freeze `c79fd4826627bf61faf5d90540a014d243a59edd`。旧 M9.1 worktree `<openEuler 工作目录>/LiteTest-MAS-m9_1-freeze-7c7` 继续保留，M9 freeze worktree、M9 公开结果、Dashboard 与发布标签均未触碰。

候选 worktree 不提交 Git 忽略的 processed dataset；为运行仅限本地 Sandbox 的既有测试，两端仅将现有的 `mbpp_tasks.jsonl` 与 `humaneval_plus_tasks.jsonl` 以同卷硬链接提供给 worktree，不产生副本、不变更文件内容、不将 private tests 加入 Git，也不把它们传入 Agent、Prompt、Protocol、StateVector、SharedMemory、公开记录或日志。Windows 全量测试为 `97 passed in 110.35s`，openEuler 全量测试为 `96 passed, 1 skipped in 59.25s`；两端 M9.1 freeze 专项测试均为 `14 passed`。

两端 Spec Verifier 均返回 `valid=true`、`task_plan_count=240`；fake canary 均有效；Mock dry-run 均为 `planned=240`、`completed=0`，且临时输出目录没有 `completion.json`。本阶段不调用真实模型、不生成真实 canary 或正式 M9.1 记录。P9.15 验收通过，允许在该独立候选 worktree 上按固定 S2/MBPP 与 S4/HumanEval+ 组合执行两项真实 canary；真实 canary 完成并审计前仍禁止启动正式 240 条实验。

唯一下一步是：在 openEuler 候选 worktree `c79fd4826627bf61faf5d90540a014d243a59edd` 上执行 S2/MBPP 与 S4/HumanEval+ 两项真实 canary，并进行独立公开字段泄漏审计。

## M9.1 P9.16 候选 freeze 真实 canary 与公开审计

P9.16 仅在 openEuler 的候选 detached worktree `c79fd4826627bf61faf5d90540a014d243a59edd` 执行预注册的两项真实 canary：S2/MBPP 的 `mbpp_sanitized:591` 与 S4/HumanEval+ 的 `humaneval_plus:HumanEval/27`。服务 `/health` 与 `/v1/models` 预检通过；SSH 非交互会话未继承 LLM 环境变量，故仅对本次命令显式提供 Spec 已固定的 OpenAI-compatible 服务参数，未修改远端环境文件、模型服务或生成配置。

S2 canary 的 `parse_status=success`、`task_success=true`，private official tests 为 `3/3`；其公开模型计量为 prompt/completion/total Token `237/118/355`，Protocol Payload 为 `433` bytes。S4 canary 的 `parse_status=syntax_error`、`task_success=false`、`final_status=failed_official_tests`；该质量负结果按原样保留，不据此调参或更换任务。S4 的公开模型计量为 `282/256/538` Token，Protocol Payload 为 `568` bytes，StateVector 为 `1` 个、`33` bytes；首次独立任务无可接受 Memory，query/hit/accept/reuse 为 `1/0/0/0`。两项均为 canary，不构成正式 M9.1 结论。

`audit_m9_1_canary.py` 对两条公开记录返回 `valid=true`、`record_count=2`、`task_success_count=1`、错误列表为空。独立字段和路径扫描未发现 private tests、candidate code、raw response、官方测试字段、凭据或绝对路径；两条记录的 `public_leakage_count=0`。候选 worktree 仍为干净 detached HEAD，未生成 `runs/m9_1/completion.json` 或任何正式 240 条记录。M9、旧 M9.1 失效审计产物、Dashboard、发布标签均未改动。

P9.16 验收通过。M9.1 的 unit tests、Windows/openEuler 全量测试、fake canary、两项真实 canary 与公开泄漏审计门槛均已完成；下一阶段只允许在相同候选 freeze worktree 启动一次完整 240 条正式运行。

唯一下一步是：在 openEuler 候选 worktree `c79fd4826627bf61faf5d90540a014d243a59edd` 上以固定 Spec 启动一次 M9.1 正式 240 条运行，并保留所有 final 记录、checkpoint 与失败分类。

## M9.1 P9.17 正式 240 条运行完整性与公开审计

P9.17 已在 openEuler 的独立 detached worktree `<openEuler 工作目录>/LiteTest-MAS-m9_1-freeze-c79` 完成一次 M9.1 正式 240 条运行。运行固定在 freeze SHA `c79fd4826627bf61faf5d90540a014d243a59edd`，使用确定性 Spec SHA `3ad520c75bb66e8a4617daa64d6824183cbeaa5a1e1cb01dcd50035f145231f6`；未改变任务、顺序、模型、组件、生成参数、评测边界或统计方法。

Strict Verifier 返回 `valid=true`，`planned=240`、`final=240`、缺失和重复均为 `0`。公开结果递归泄漏审计覆盖 240 条 final records，返回 `valid=true` 与 `public_leakage_count=0`。运行结果包含 `135` 条 `completed_success` 和 `105` 条 `failed_official_tests`；未发现基础设施失败。失败记录按原样保留，不能被重新分类、删除或作为调参依据。

此前在 `87c4461` 的首次 240 条运行及其公开审计产物继续保留，但因计量默认值覆盖错误而无效，不得用于有效 M9.1 计量结论。本阶段未修改 M9 freeze `cc7aac0417afb6acab47baaf7449459692fa9444`、`v1.0.0-experiment`、M9 原始公开结果、`reports/m9` 或冻结 Dashboard。

P9.17 完整性与公开审计验收通过。唯一下一步是：公开结果聚合、统计与 M9.1 报告。

## M9.1 P9.18 公开结果聚合入口修复

P9.18 的公开聚合器仅读取已通过 Strict Verifier 的 `public/tasks` final records，并在读取前拒绝私有字段。Windows 直接执行 `python scripts/aggregate_m9_1_results.py --help` 曾因脚本入口未将仓库根目录加入模块搜索路径而失败；现已以标准库 `sys.path` 的最小兼容处理修复。该修复不读取、不修改 M9.1 正式运行目录，不调用模型，不访问 private tests、candidate code 或 raw response。

Windows 专项回归 `python -m pytest tests/test_m9_1_aggregation.py tests/test_m9_1_verifier.py tests/test_m9_1_runner.py -q` 为 `9 passed`，并新增了从仓库根目录直接启动聚合脚本帮助入口的测试。下一步是在 openEuler 主工作树同步此提交后，对冻结目录的 240 条公开 final records 执行一次只读聚合。

P9.18 首次公开聚合审计发现：正式记录中的 Memory 计数是 sequence 累计值，旧聚合器直接按任务求平均会失真；dataset、task-group 和 seed 汇总也必须保留 `experiment_group` 维度，不能混合 S1-S4。修正后的聚合器按 `plan_index` 将累计 Memory 计数还原为逐任务增量，并从计数总和重算可定义比率。Runner 在建立 Protocol 指标差分基线前已生成握手，因此正式记录中的握手零值不能解释为没有握手，聚合统一标记为 `unavailable`。该修正只处理公开记录，不修改 freeze、Spec 或正式结果。
## M10 跨数据集 240 条正式实验完成（2026-07-19）

M10 正式实验已在分支 `experiment/m10-compact-protocol-v3` 的 freeze commit `87258a0841bce3eb10e0feea71412ac37d91710d` 上完成。正式 Spec 为 `experiments/m10_formal_spec.json`，任务计划 hash 为 `1c57f3226e925712174fb3b22223cb9d963bfdc9011e2b4b7226cf1437f97060`，tokenizer metadata hash 为 `6edb30b3dc846025c1e9f192936f3ee1290273d2a793135f7af798d0ed9e364b`。运行前 `python -m pytest tests -q` 为 `133 passed`。

HumanEval+ 门控 H1/H2 均通过。H1 为 8 条 bounded canary，H2 为 40 条完整 seed 42 sequence；两者均为 `audit valid=true`、semantic hash `1.0`、prompt coverage `1.0`、infrastructure failure `0`、unknown reference `0`、public leakage `0`。H2 中 C1/C2/C3/C4 task success 均为 `6/10`。

正式目录为 `runs/m10/formal_cross_dataset_240_20260719/`，图表目录为 `reports/m10/formal-cross-dataset-figures-20260719/`。正式审计为 `valid=true`，`240/240` records，semantic hash match rate `1.0`，prompt semantic coverage rate `1.0`，infrastructure failure `0`，unknown reference `0`，public leakage `0`，duplicate registration bytes `0`。pooled 指标为 C1 `105282` wire bytes、C2 `84264`、C3 `35388`、C4 `35148`；C2/C3/C4 相对 C1 wire saving 分别为 `19.96%`、`66.39%`、`66.62%`。pooled Provider Prompt Token 四组均为 `11250`，Completion Token 均为 `2241`，task success 均为 `42/60`，official tests 均为 `93/123`。

确定性审计显示 seeds 42/43/44 在 temperature=0 下完全一致：seed output agreement rate `1.0`，deterministic repeat detected `true`，effective unique task count `20`，effective cluster count `80`，technical replicate count `160`。因此三 seed 主要证明复现性和基础设施稳定性，不作为 3 倍独立质量样本；正式统计解释以 task_id cluster 为主要单位。

M10 当前满足本地正式实验的工程与通信条件；质量配对在本次记录中 observed delta 均为 `0.0`，四项比较状态均为 `true`，但结论必须带有 deterministic technical replicate 限制。尚未完成 openEuler 复现，因此不能把 Windows 本地结果声明为最终跨平台正式结论。未修改 M9/M9.1 冻结数据、Spec、报告、Dashboard 或标签；未 push，未合并 main。

唯一下一步：在 openEuler 上以相同 freeze、Spec、任务计划和 tokenizer 元数据执行复现审计，确认正式结果可跨平台复现。
## M10 Windows 正式统计口径修正（2026-07-19）

已补充 Windows 240 条正式结果的统计口径：`raw_record_count=240`，`effective_unique_task_count=20`，`quality_cluster_count=20`，`group_task_cell_count=80`，`technical_replicate_count=160`，主要质量统计单位为 `dataset_task_id`。`runs/m10/formal_cross_dataset_240_20260719/formal_statistics.json` 记录三类通信区间、分任务 saving 分布和分数据集 break-even。

三 seed 的 saving 点值区间被限定为 `seed_replicate_ci`，不再解释为 task-cluster statistical uncertainty。task-cluster bootstrap CI 为：C2 `8.38%–21.64%`，C3 `61.26%–69.14%`，C4 `61.50%–69.40%`；dataset-stratified bootstrap CI 为：C2 `11.10%–18.54%`，C3 `61.37%–69.06%`，C4 `61.62%–69.31%`。Break-even 分数据集结果为：MBPP C2 第 4 轮、MBPP C3/C4 第 1 轮；HumanEval+ C2/C3/C4 均第 1 轮；pooled C2/C3/C4 均第 1 轮。

质量状态仍记录为 `true`，但限定为本次固定 20 个唯一任务、temperature=0 确定性推理下所有配对差值为 0；不得解释为三 seed 独立样本或广泛统计泛化证据。新增 `scripts/analyze_m10_formal_statistics.py` 和 `scripts/compare_m10_platform_results.py` 仅用于公开后处理与跨平台比较，不改变 formal freeze 的核心实验运行代码。

唯一下一步：提交 Windows 正式报告与公开图表后，在真正的 openEuler 24.03-LTS-SP3 环境上按 O1/O2/O3 门控执行跨平台复现。
## M10 openEuler 跨平台复现完成（2026-07-20）

M10 已在 openEuler 24.03-LTS-SP3 virtual machine 上完成 O1/O2 门控和 240 条正式复现。openEuler checkout formal freeze `87258a0841bce3eb10e0feea71412ac37d91710d`，source tree hash `fcdef8780279fae9a4ca1736926d6843e967cfef`，task plan hash `1c57f3226e925712174fb3b22223cb9d963bfdc9011e2b4b7226cf1437f97060`，tokenizer metadata hash `6edb30b3dc846025c1e9f192936f3ee1290273d2a793135f7af798d0ed9e364b`。openEuler 全量测试为 `132 passed, 1 skipped`。为加载 tokenizer，openEuler 通过离线 manylinux wheels 安装 `transformers` 和 `tokenizers`；未修改源码、协议算法、Spec、任务或评测逻辑。

模型服务为同一 Windows-hosted llama.cpp GGUF，通过 SSH reverse tunnel 映射到 openEuler runner 的 `127.0.0.1:8000`；模型 artifact SHA256 为 `7b064f5842bf9532c91456deda288a1b672397a54fa729aa665952863033557c`。因此本次结论是 openEuler runner 与协议/评测复现，模型服务不是 openEuler 本机加载。

O1 smoke 合计 `8/8` records，O2 single-seed cross-dataset sequence 合计 `80/80` records，均通过审计。正式目录 `runs/m10/openeuler_formal_cross_dataset_240_20260720/` 审计为 `valid=true`，record count `240`，semantic hash `1.0`，prompt coverage `1.0`，infrastructure failure `0`，unknown reference `0`，public leakage `0`，duplicate registration bytes `0`。

openEuler pooled 指标与 Windows 完全一致：C1 `105282` wire bytes、C2 `84264`、C3 `35388`、C4 `35148`；C2/C3/C4 saving 为 `19.96%`、`66.39%`、`66.62%`；四组 Provider Prompt Token 均为 `11250`，Completion Token 均为 `2241`，task success 均为 `42/60`，official tests 均为 `93/123`。跨平台比较为 `reproduced`，candidate agreement、task success agreement 和 official result agreement 均为 `1.0`，wire/prompt token relative difference 均为 `0.0`。

当前可作为最终比赛报告结论：CompactProtocol V3 在 Windows 与 openEuler 24.03-LTS-SP3 的固定任务、固定模型 artifact 和固定推理设置下，均显著降低 Agent 间 Wire Bytes，并在本次评测任务上保持与 Text baseline 相同的观察质量。仍不得声明三 seed 是独立随机样本、C4 稳定节省 Provider Prompt Token、StateVector 或 Memory 单独提升质量，或约 66% saving 可泛化到所有 Agent 系统。

唯一下一步：整理最终交付包时只引用本次 Windows 与 openEuler 的公开 aggregate、audit、comparison 和报告，不纳入 `_v1` 作废诊断目录。
## M10 最终交付固化（2026-07-19）

本阶段不新增算法实验、不重跑 240 条正式实验，只对 M10 Windows 正式结果与 openEuler Runner 复现结果进行公开交付固化、证据 Manifest、Claims Matrix、复现文档和最终审计整理。当前 M10 formal freeze 仍为 `87258a0841bce3eb10e0feea71412ac37d91710d`，Windows result commit 为 `166c9757be9ebcf909654d2fc5f36d598a52f7e8`，本阶段未修改 M9/M9.1 冻结数据、Spec、结果、Dashboard 或标签。

跨平台状态口径已拆分：`runner_protocol_reproduction_status=reproduced`，`native_inference_reproduction_status=not_run`，`cross_platform_client_reproduction_status=reproduced`，`full_native_cross_platform_inference_status=unavailable`。原因是 openEuler 24.03-LTS-SP3 Hyper-V VM 作为 Runner 执行协议栈、Parser、Sandbox、Evaluator 和公开聚合，但模型推理服务通过 SSH reverse tunnel 调用 Windows-hosted llama.cpp OpenAI-compatible API；openEuler VM 未本机加载 GGUF。最终报告必须写作 openEuler Runner/协议栈复现，不得写作 openEuler 本机 Llama 3.1-8B 推理部署。

新增最终交付材料位于 `reports/final/`、`release/m10_final_public_manifest.json`、`release/m10_final_checksums.txt`，并新增默认不触发模型调用的复现/校验脚本。PPTX 检查显示现有 `LiteTest-MAS赛事演示.pptx` 为 10 页，但内容仍以 M9/M9.1 为主，未覆盖最新 M10 正式数值和 openEuler Runner 表述；MP4 检查显示 `LiteTest-MAS演示视频.mp4` 为 1280x720、10 fps、44.5 秒且无音轨标记，不能作为最终有声讲解视频。承诺书仍需真实参赛主体提供和签署；若缺失，最终交付审计保持 `valid=false`。
## M11 Authentic MAS 阶段 0/1 离线启动（2026-07-19）

已从 M10 RC `68f86a5e00edb24a39c0b6203d6184be91a8813a` 新建分支 `experiment/m11-authentic-mas-transport-codeact`。本阶段只完成 Current-System 真实性审计、M11 独立目录、离线 runtime 骨架、mock 故障闭环、Transport receipt、byte ledger、Evidence-Gated Memory schema、StateVector trace 和 sandbox fallback；未运行真实模型 canary，未运行十任务实验，未运行新的 240 条实验，未 push、未 merge main、未创建 tag。

Current-System 审计结论：M10 正式任务每条主要只有一次 `backend.generate()`，位于 `experiments/m10_runner.py` 的候选生成路径；Planner、Retriever、Summarizer 是逻辑角色或 Python/template 处理，不是独立 LLM Agent；Executor 是工具；历史 TestGen 命名不准确，M11 已改由 Solver Agent 负责候选实现。M10 通信字节主要来自进程内序列化/应用层估算，不是 socket/IPC send 边界 receipt。Memory 主结果来自固定公开摘要/runner 选择，不是由真实历史任务经验逐步写入。

M11 新增离线主链为 Planner → Retriever → Solver → Executor Tool → Critic → Solver repair → Executor Tool → Summarizer。mock 故障闭环输出位于 `runs/m11/stage1_mock_gate_20260719/`：`logical_agent_count=6`、`llm_backed_agent_count=5`、`provider_request_count=6`、Planner `1`、Retriever `1`、Solver `2`、Critic `1`、Summarizer `1`、`repair_round_count=1`、`critic_feedback_applied_count=1`、首轮候选 hash 与修复候选 hash 不同。该结果只使用 mock provider，不构成真实模型质量证据。

Transport 阶段 1 已实现固定二进制帧头、checksum、payload length 校验、TransportReceipt 和 `protocol_total_bytes=sum(receipt.total_bytes_written+ack+retry)` 的 golden fixture；`InMemoryTransport` 仅用于单元测试，`TcpSocketTransport`/`UnixSocketTransport` 当前仍为接口占位，不能作为真实 socket 证据。当前环境缺少 `cbor2` 和 `msgpack`，因此 payload codec 在 Spec 中标记为 freeze 前待定；真实 canary 前必须补齐并冻结 CBOR 或 MessagePack 实现。

Sandbox 当前能力级别为 `process_timeout_only`。`scripts/audit_m11_sandbox.py` 显示 `import os`、`import subprocess`、`import socket`、读取 env、`eval/exec` 被 static policy blocked；无限循环和过大 stdout 被 limited。该 fallback 不等价于 Linux namespace/bubblewrap 隔离，后续 openEuler 阶段必须单独验证强隔离能力。

验收命令：`python -m pytest tests/m11 -q` 为 `5 passed`；`python -m pytest tests -q` 为 `138 passed`；`git diff --check` 通过。尚未创建 M11 freeze，因为真实 TCP/Unix socket、最终 CBOR/MessagePack codec、真实 task_id 绑定和 freeze 前 policy hash 仍未完成。
## M11 Stage 2 Windows 离线基础设施推进（2026-07-19）

在分支 `experiment/m11-authentic-mas-transport-codeact` 上继续推进 M11 Stage 2。已实现真实 AF_INET loopback `TcpSocketTransport`，发送端使用循环 `socket.send()` 累计 `actual_bytes_written`，接收端使用 `read_exact()` 累计 `actual_bytes_read`；`scripts/audit_m11_socket_transport.py` 在 Windows 本地通过，两个测试消息的 sender/receiver application-layer bytes 完全一致。新增进程级 Agent Worker/Broker，`runtime/agent_worker.py` 确保 `backend.generate()` 发生在角色 worker 进程内；Windows mock process gate 显示 Planner、Retriever、Solver、Critic、Summarizer 分别运行在 5 个独立 PID，request_id 和 prompt_hash 均不同。

已从 MBPP-Sanitized 公开字段绑定 M11 真实 task_id，不读取 official/private tests，不依据 M10 成败或模型输出反向选择。当前 manifest hash：related task manifest `4e6b1689b8b96ce2375ba04cd01ceb26fd5f26a93f934bf5057499f73ca53be6`，negative control manifest `b8e836c98dd99b70b54b5cbd970bdb3b08cfe6dc2a5127ca49095380147b8879`，task relation graph `42a9d82adf135bc1eb15b2844cfd0273cd9a8fac6b46fd5b03513d3825400233`。Memory policy hash 为 `743a46a8b2d4d54b06ab7762d5222301994a1464168fc7669cb2aa66cfd1faa8`，sandbox policy hash 为 `41d8bb0c98ab21a3d14fc1ee2c94e3bd516f09de5dcdca8e5c6c2303c8cd85d0`。

Stage 2 Windows offline gate 目录为 `runs/m11/stage2_windows_offline_gate_20260720/`，包含 process、TCP socket、sandbox、memory policy 和 codec gate。process/TCP/sandbox/memory gate 在 Windows 侧通过；codec gate 按预注册规则保持 invalid，因为当前环境未安装 `cbor2` 或 `msgpack`，且 openEuler 同版本依赖未验证。openEuler offline gate 未执行，目录 `runs/m11/stage2_openeuler_offline_gate_20260720/` 仅写入 blocker：当前 Windows workspace turn 没有 openEuler runner 访问通道。

因此本阶段不得创建 M11 freeze，不得运行 real canary。当前可声明的真实进展限于 Windows 本地真实 socket byte accounting、进程级 worker mock gate、公开任务绑定和 policy 文件；不能声明跨平台 golden vector 一致、openEuler sandbox 强隔离、真实模型多 Agent 证据、T1/T4 canary 结果或进入十任务实验条件已满足。
## M11 Stage 2.5 TCP/Codec/Task-Control pre-freeze candidate（2026-07-20）

已在 `experiment/m11-authentic-mas-transport-codeact` 上完成 Windows Stage 2.5 离线基础设施候选：完整 Planner→Retriever→Solver→Executor→Critic→Solver→Executor→Summarizer Mock 链通过真实 AF_INET loopback TCP frame 路由，5 个 LLM-backed 逻辑角色分别运行在独立 Worker PID 中，Provider Mock 调用发生在 Worker 进程，Broker `provider_request_count=0`。Windows gate 输出目录为 `runs/m11/stage2_5_windows_end_to_end_gate_20260720/`，结果 `valid=true`、`tcp_message_count=42`、`sender_receiver_byte_match_rate=1.0`、`state_memory_prefilter_use_count=1`、`state_fallback_use_count=1`、`error_state_rejection_count=7`、Memory generated/accepted/rejected/applied 为 `2/1/1/1`，future-task leakage 和 private leakage 均为 0。

Codec 候选固定为 Canonical CBOR `cbor2==5.6.5`，Windows golden vectors 已生成，但 openEuler CPython 3.11 x86_64 依赖安装和 golden vector parity 尚未验证，因此 `codec_frozen=false`、`cross_platform_match=false`。已生成 openEuler 离线门控包 `release/private/m11_openeuler_gate_bundle_20260720.tar.gz`，但当前 Windows 环境未执行 openEuler gate。

任务重审只使用公开 candidate manifest 字段，不使用 M10/M11 成功率、candidate output、official/private tests 或 reference solution。Family B 已收窄为数组搜索/顺序统计，Negative Control 已改为标量数值/几何任务；`within_family_mean_relation=0.6052`、`within_family_min_relation=0.58`、`negative_control_max_relation=0.22`。

Freeze readiness 输出为 `runs/m11/m11_freeze_readiness_20260720.json`，当前 `freeze_ready=false`，阻塞项为 `codec_cross_platform_unverified`、`openeuler_offline_gate_missing`、`openeuler_sandbox_unverified`、`unix_socket_unverified`。本阶段未创建 M11 Freeze、未运行真实模型 Canary、未运行十任务实验、未 push、未 merge main、未创建 tag，且未修改 M9/M9.1/M10 冻结内容或 M10 正式 records。
## M11 V8 本地传输语义证据

已完成 Windows 本地 normal、retry 与 reconnect 的生产角色链证据闭环。运行时账本采用版本化字段并由独立 verifier 从原始 sender/receiver JSONL 重建；retry 保持连接 epoch，reconnect 在替代连接成功后递增并对仍 pending 的同一消息执行真实重发。该记录仅说明本地语义验证，未运行 openEuler，未进入 Stage 3，未创建 Freeze，也未运行真实 Canary 或正式实验。

## M11 V8R3R2 Windows 正式证据（2026-07-25）

V8R3R2 在独立 worktree `experiment/m11-v8r3-linux-ready-formal` 完成 Windows 正式证据运行，目录为 `runs/m11/stage2_5_v8r3r2_windows_formal_20260725/`。四组均为真实 AF_INET TCP worker 与 Windows-hosted `local-llama31-8b-instruct` provider：T（Text）、P（Canonical-CBOR）、PS（CBOR+33-byte StateVector）、PSM（CBOR+StateVector+Memory）。独立 verifier 从原始任务结果、角色 trace、StateVector 生命周期、Memory 时间顺序和收据重建结论，结果为 `valid=true`、manifest/security 均有效、Text/P 逻辑语义输入一致、四组 sender/receiver application-layer byte totals 完全相等。

实测 socket 写入字节为 T `229424`、P `216641`、PS `222262`、PSM `213877`；因此本次固定运行中 P 相对 T 的 application-layer bytes 变化为约 `-5.57%`。PS、PSM 均记录 `10` 个 Solver StateVector 使用事件和 `660` StateVector bytes；PSM 记录 Memory query/hit/accept/inject/reuse/effective-reuse 为 `10/2/1/1/1/1`，符合前序同 family 任务才可见的策略。质量和时延为这一次固定任务、固定模型调用的观测值，不作一般化或因果优越性声明。

较早的 `stage2_5_v8r3_windows_formal_20260725/` 是首次实现运行；`stage2_5_v8r3r1_windows_formal_20260725/` 因 T/P Critic 输入包含不同 executor failure classification 导致逻辑语义 hash 不一致，均保留为诊断，不得纳入 V8R3R2 正式结论。R2 仅将固定的 `public_executor_failed` 状态传入 Critic，精确 failure classification 仍只保留在 Executor 原始公开结果中。

当前不可设置 `openeuler_v8r3_gate_passed` 或 `eligible_for_stage3_review`：同一源码、冻结输入与离线依赖尚未在 openEuler 24.03-LTS-SP3 运行和独立验证。`metadata_commit_created=false`、`stage3_started=false`、`freeze_created=false`、`real_canary_started=false`、`ten_task_experiment_started=false`、`push_merge_tag_status=none`。

唯一下一步：制作可移植 V8R3R2 bundle，并在 openEuler 24.03-LTS-SP3 以远程 Windows-hosted provider 复现四组运行和跨平台独立验证。

## M11 V8R3R2 Linux bundle 已构建（2026-07-25）

已构建并在 Windows 本地进行结构独立验证的离线 bundle：`release/private/m11_openeuler_v8r3r2_bundle_20260725.tar.gz`。其大小为 `9002824` bytes，SHA256 为 `3b652584a3091d92c6055e834646f097b437f803d882730bb1b5e6b218a844f5`，绑定 source commit `734e9868d3e1c2abd46c9ff7924e67731fc07f56` 和 tree `a59c492331a61546b2d1aa7fac3dba0d0b6b50e6`。

bundle 包含 portable Git context、V8R3R2 runner/verifier、精确离线 lock（`cbor2==5.6.5`、`pytest==9.0.3`）及来自既有 openEuler V7 Gate 验证目录的 7 个 CPython 3.11 manylinux x86_64 wheel。构建时逐 wheel ZIP/METADATA/名称/版本和 SHA256 审计；bundle verifier 已验证 tar 单一顶层、无绝对/上跳/链接/设备/FIFO 成员、所有 checksum、wheel manifest、platform topology 和入口脚本，结果 `valid=true`。该步骤没有连接或启动 openEuler，未产生 Linux 实验结果。

唯一下一步：将此 SHA 固定的 bundle 提供给 openEuler 24.03-LTS-SP3，使用 `M11_V8R2_LLM_BASE_URL` 指向 Windows-hosted provider 后执行四组运行和独立验证。

## M11 openEuler HostOnly SSH 已恢复（2026-07-25）

在用户明确授权修改当前原 VM 的来宾网络与 `sshd` 后，已通过一次 Hyper-V 停止/启动恢复 HostOnly 连通性。当前来宾 `openEuler-24.03-LTS-SP3` 的 `eth1=192.168.77.2/24`，MAC `00:15:5D:02:56:04` 与宿主邻居记录一致，TCP 22 和 key-only BatchMode SSH 均成功；`sshd=active`。环境只读检查为 openEuler 24.03 LTS-SP3、Python 3.11.6、MemAvailable 约 2.9 GiB、SwapTotal 4.0 GiB、根盘可用 32 GiB。

本次仅恢复连接，未传输 V8R3R2 bundle、未安装依赖、未启动 Gate、未生成 Linux result，所有 Stage3/Freeze/Canary/正式实验标志仍为 false。
