# M11 Literature Basis

## 已证明

M11 设计借鉴以下方向，但不声称复现论文结果：

- AutoGen：多 Agent 对话与工具协作。
- AgentPrune：消息图冗余与 Token 成本。
- CodeAct：执行动作和 observation 后的多轮修订。
- Reflexion：外部反馈驱动的情景记忆。
- MemGPT：分层记忆与上下文管理。
- Voyager：经验证技能库和迭代反馈。
- A-MEM：结构化属性、标签、连接和记忆演化。
- CBOR RFC 8949：紧凑二进制结构化表示。

## 当前任务范围内观察到

当前仓库只实现 M11 离线门控骨架，不运行真实论文基准。

## 尚未证明

尚未证明 M11 多 Agent、Memory 或 CodeAct 带来泛化质量收益。

## 失败和负结果

无。

## 安全与泄漏审计

文献依据不改变 private tests 隔离边界。

## 与 M10 的关系

M10 是通信效率证据；M11 是真实性增强阶段。
