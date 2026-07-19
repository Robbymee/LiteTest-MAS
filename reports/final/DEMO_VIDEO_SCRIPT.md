# 演示视频脚本

建议时长 3–5 分钟。当前仓库已有 MP4，但本阶段不伪造其具备完整讲解音轨。

1. 0:00–0:20 项目背景：多 Agent 代码任务中的通信成本、安全评测边界和复现问题。
2. 0:20–0:50 系统架构：逻辑角色、Protocol、State、Memory、Sandbox。
3. 0:50–1:30 多 Agent 流程：公开任务进入 Prompt，private tests 只在 Sandbox 执行。
4. 1:30–2:20 CompactProtocol V3：Session Registry、短引用、receiver-known cache。
5. 2:20–3:00 StateVector/Memory：Full/Delta 和 Memory Reference 的字节计量。
6. 3:00–4:00 Windows 240 条正式结果：C3 66.39%，C4 66.62%，质量一致。
7. 4:00–4:40 openEuler Runner 复现：同一远程 llama.cpp 服务，Runner/协议/评测复现。
8. 4:40–5:00 创新与限制：不能泛化到所有任务，native openEuler inference 未运行。
