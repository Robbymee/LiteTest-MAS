# M11 Stage 2.5 End-to-End TCP Gate

## 已证明

- Windows Stage 2.5 Mock gate 使用真实 AF_INET loopback TCP frame 连接完整 Agent 链。
- Planner、Retriever、Solver、Critic、Summarizer 在 5 个独立 Worker PID 中运行。
- Broker 只负责启动、路由和 trace 收集，`broker_provider_request_count=0`。
- Worker Mock Provider 请求分布为 Planner 1、Retriever 1、Solver 2、Critic 1、Summarizer 1。
- Executor observation 通过 TCP 路径进入 Critic，Critic advice 通过 TCP 路径进入 Solver。
- `runs/m11/stage2_5_windows_end_to_end_gate_20260720/audit.json` 显示 `valid=true`、`tcp_message_count=42`、`sender_receiver_byte_match_rate=1.0`。

## 当前任务范围内观察到

- 该 gate 仍使用 MockBackend，仅验证进程、路由、协议和审计基础设施。
- 该 gate 不构成真实模型多 Agent 证据。

## 尚未证明

- 真实模型多 Agent 协作质量。
- openEuler 端到端一致性。
- Protocol 正式通信节省。

## 失败和负结果

- 尚无 openEuler Stage 2.5 结果，因此不得创建 M11 Freeze。

## 安全与泄漏审计

- Stage 2.5 gate 未保存 candidate code、raw response、private tests 或凭据。

## 与 M10 的关系

- M11 是独立增强阶段，不修改 M10 formal freeze 或 M10 正式 records。
