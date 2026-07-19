# LiteTest-MAS 最终技术报告

## 1. 项目背景和目标

LiteTest-MAS 研究低开销多角色代码任务协作。目标不是构造更大的 Agent 系统，而是在固定任务、固定模型和安全评测边界下，量化结构化通信、状态增量和共享记忆对通信成本与观察质量的影响。

## 2. 总体架构

系统包含 Planner、Retriever、Executor、Summarizer 等逻辑角色。公开任务只包含 agent-visible 字段；candidate code、private tests、raw response、private traceback 和凭据不进入公开记录。

## 3. 多角色协作流程

每个任务经过任务上下文组织、检索/记忆引用、Executor Prompt 编译、候选解析、Private Sandbox official-test 评测和脱敏聚合。逻辑角色不等于独立 LLM 实例。

## 4. CompactProtocol V1/V2/V3 演进

V1 提供基础结构化消息，V2 引入 registry 和短引用，V3 修复 sequence 级重复注册问题，保证 capability/schema/template 只在 sequence 内注册一次，task/memory 通过 canonical hash 去重。

## 5. Session Registry 与短引用

Protocol Session scope 为 dataset + seed + experiment group。Registry 本地 resolve 不计入 Wire Bytes；receiver-known cache 防止重复发送 registration。

## 6. StateVector Full/Delta

State Full 只在需要时发送，后续 unchanged state 不重复传输，变化部分以 Delta 计量。

## 7. GatedSharedMemory

Memory 只保存公开安全摘要，按 gate 决策和预算注入。Memory Reference bytes 与 Memory Registration bytes 独立计量，但不声明 Memory 单独提升总体质量。

## 8. Prompt Compiler 与 Safe Fallback

C4 使用 Safe Compact Prompt Compiler。必要语义包括 function name、signature、description、公开约束和 code-only 指令；如果 coverage 不足或 Memory 冲突，fallback 到 lossless compact prompt。

## 9. M9 原始主实验

M9 是历史主实验，提供早期多配置对照。其结论只适用于固定任务、固定模型和当时配置。

## 10. M9.1 严格复现

M9.1 引入独立 Spec、Strict Verifier、公开 final records 和 openEuler 正式运行，修正早期计量覆盖问题。

## 11. M10-A 通信层实验

M10-A 比较 C1/C2/C3：相同 canonical semantics、相同最终 LLM Prompt，只比较通信编码、registration、frame、state delta 和 wire bytes。

## 12. M10-B 端到端消融

M10-B 比较 C1 与 C4。C4 允许 Safe Compiler、Memory routing、Novelty Gate 和 receiver-known cache，但不得删除任务必要语义。

## 13. MBPP 结果

MBPP pooled：C1 wire bytes `38286`，C3 `12909`，C4 `12789`。C3 saving `66.28%`，C4 saving `66.60%`。C1-C4 task success 均为 `24/30`，official tests 均为 `75/93`。

## 14. HumanEval+ 结果

HumanEval+ pooled：C1 wire bytes `66996`，C3 `22479`，C4 `22359`。C3 saving `66.45%`，C4 saving `66.63%`。C1-C4 task success 均为 `18/30`，official tests 均为 `18/30`。

## 15. Windows 240 条正式实验

Windows 正式结果：240/240 records，audit valid=true，C3 pooled wire saving `66.39%`，C4 `66.62%`。C1/C2/C3/C4 task success 均为 `42/60`，official tests 均为 `93/123`。

## 16. openEuler Runner 复现

openEuler 24.03-LTS-SP3 VM 执行 Runner、协议栈、Parser、Sandbox、tokenizer 和公开聚合。模型服务为同一 Windows-hosted llama.cpp GGUF，通过 SSH reverse tunnel 访问。openEuler 没有本机加载 GGUF。

## 17. 跨平台一致性

Windows/openEuler 配对 240 条记录：Wire Bytes、Provider Prompt Token、Completion Token、candidate SHA、task success 和 official-test pass count 完全一致。runner_protocol_reproduction_status=`reproduced`，native_inference_reproduction_status=`not_run`。

## 18. 安全和隐私审计

公开结果不包含 candidate code、raw response、private tests、private traceback、凭据、用户名或本地绝对路径。审计显示 public leakage count 为 0。

## 19. 统计单位和局限性

raw records 为 240；unique dataset-task 为 20；group-task cells 为 80；technical replicate records 为 160。temperature=0 下三 seed 是确定性技术复现，不是独立随机样本。

## 20. 比赛可声明结论

在固定 MBPP 与 HumanEval+ 任务、固定 Llama 3.1-8B GGUF artifact 和 temperature=0 推理设置下，CompactProtocol V3 通信层方案 C3 将 pooled Agent Wire Bytes 降低 66.39%。C3 与 Text baseline 获得相同的 Provider Prompt Token、任务成功数和 official-test 结果。openEuler 24.03-LTS-SP3 Runner 通过同一远程 llama.cpp 服务复现了协议计量与评测结果。

## 21. 后续工作

需要在资源充足的 openEuler 主机上补充 native inference test；扩展更多任务和模型；将 latency 评估与硬件因素分离；进一步验证 C4 是否能在不损害质量的前提下降低 Provider Prompt Token。

## 指标口径

- Wire Bytes：Agent 间实际通信编码字节。
- Agent Text Token：Agent 通信文本 token 估算/计量。
- LLM-visible Prompt Token：模型可见上下文 token。
- Provider Prompt Token：Provider 返回的 prompt token。
- Completion Token：Provider 返回的 completion token。
- Provider latency：模型服务请求耗时。
- total wall time：端到端任务墙钟时间。
