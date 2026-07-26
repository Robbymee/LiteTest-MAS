# M11 Current-System 真实性审计

## 已证明

静态追踪显示，M10 正式 runner 的真实候选生成路径在每个任务中调用一次 `backend.generate()`。该调用位于 `experiments/m10_runner.py`，Prompt 面向代码求解，历史命名中包含 Executor/TestGen 语义混用问题。

| Role | Independent model request | Reads role input | Generates new output | Updates state | Affects next action |
|------|---------------------------|------------------|----------------------|---------------|---------------------|
| Planner | no | template/public task | logical message | no independent local state | only through constructed text/protocol message |
| Retriever | no | fixed memory/context | Python routing | no independent local state | memory inclusion only |
| Solver/TestGen historical caller | yes, one request | compiled task prompt | candidate code | provider response record | directly determines candidate |
| Executor | no, tool | candidate/public harness | execution result | sandbox result | final scoring path; no model repair loop in M10 |
| Critic | absent | absent | absent | absent | absent |
| Summarizer | no | execution summary fields | logical summary | no independent local state | no follow-up model decision |

## 当前任务范围内观察到

- `provider_request_per_m10_task = 1`
- `agent_count` 不能按逻辑事件直接解释为独立 LLM Agent 数。
- Executor 输出不会进入 Critic→Solver 修复闭环。
- 当前 TestGen 名称不准确；候选实现应由 Solver 负责。
- 当前 Memory 主结果来自固定公开摘要/runner 选择，不是由真实历史任务经验逐步产生。
- 当前通信字节主要来自进程内序列化和应用层估算，不是 socket/IPC send 边界 receipt。

## 尚未证明

- 多 Agent 独立决策带来质量收益。
- Memory hit 等于 helpful reuse。
- StateVector 单独改善路由或质量。
- Transport 字节等价于 TCP/IP/Ethernet 全链路字节。

## 失败和负结果

本审计本身不运行模型，不产生质量结果。

## 安全与泄漏审计

审计只读取源码和公开报告，不读取 private tests、candidate code 或 raw response。

## 与 M10 的关系

M10 结果保持有效，但其结论限定为固定任务下的应用层协议字节与观察质量；M11 另起独立阶段验证真实多 Agent、真实 Transport、Memory 证据链和 CodeAct 闭环。
