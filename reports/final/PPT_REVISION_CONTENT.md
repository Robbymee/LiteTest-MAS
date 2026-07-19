# PPT 检查与修订建议

已发现仓库根目录存在 `LiteTest-MAS赛事演示.pptx`。本阶段未直接编辑 PPTX，避免误写二进制演示文件；以下为最终应采用的 12 页内容。

1. 项目背景与痛点：多 Agent 代码任务中通信成本高，安全评测边界难维护。
2. LiteTest-MAS 总体架构：逻辑角色、Protocol、State、Memory、Sandbox。
3. 多角色工作流：Planner/Retriever/Executor/Summarizer 是逻辑职责，不是独立 LLM 实例。
4. CompactProtocol V3：sequence registry、短引用、receiver-known cache。
5. Session Registry 和短引用：去重 registration，本地 resolve 不计入 Wire Bytes。
6. StateVector 与 SharedMemory：Full/Delta、Memory Reference 独立计量，不声明单独提升质量。
7. M10 实验设计：C1 Text、C2 JSON、C3 CompactProtocol、C4 Safe Compiler 消融。
8. MBPP/HumanEval+ 结果：C3 66.39%、C4 66.62%，质量配对一致。
9. Windows/openEuler Runner 复现：openEuler Runner 使用同一远程 llama.cpp 服务，不是本机加载模型。
10. 安全审计和可复现性：private tests/raw response/candidate code 不公开，manifest 和 SHA 固化。
11. 创新点总结：通信编码、registry、safe prompt、公开审计。
12. 局限性与未来工作：seed 技术重复、native inference 未运行、C4 不声明 Prompt Token 节省。

必须删除或避免的旧表述：

- openEuler 原生部署 Llama 3.1-8B。
- C4 稳定节省 Provider Prompt Token。
- 三 seed 是独立随机样本。
- StateVector 或 Memory 单独提升总体质量。
- 每个逻辑 Agent 都由独立 LLM 驱动。
