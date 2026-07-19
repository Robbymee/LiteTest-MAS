# M11 Stage 2.5 Claims Boundary

## 已证明

- Windows 上真实 TCP Mock Agent 链可运行。
- application-layer bytes 由 `socket.send()` 返回值累计。
- Broker 不调用 provider。
- StateVector/Memory 已进入离线端到端 mock 链路。

## 当前任务范围内观察到

- 这些结论仅限 Windows MockBackend gate。

## 尚未证明

- 真实模型多 Agent。
- openEuler 端到端一致性。
- Codec 跨平台一致性。
- openEuler 强 Sandbox。
- Protocol 正式节省。
- StateVector 提升质量。
- Memory 提升质量。
- CodeAct 提升成功率。

## 失败和负结果

- openEuler gate 缺失时不得 Freeze。

## 安全与泄漏审计

- 不公开 candidate code、raw response、private tests、凭据、IP、SSH 配置或用户绝对路径。

## 与 M10 的关系

- 不把 M11 能力声明为 M10 或 M9/M9.1 历史能力。
