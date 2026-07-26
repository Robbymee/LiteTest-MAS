# LiteTest-MAS 最终 Claims Matrix

| ID | 状态 | 允许表述 | 禁止表述 | 证据范围 |
| --- | --- | --- | --- | --- |
| A | supported | 在固定 20 个代码任务、固定模型和确定性推理设置下，CompactProtocol V3 相比 Text baseline 将 pooled Wire Bytes 降低 66.39%。 | 对所有多智能体系统均可节省 66% 通信。 | Windows 与 openEuler Runner M10 240 条公开 aggregate。 |
| B | supported | C4 在保持完整 Prompt 语义后取得 66.62% Wire Bytes 节省，并获得与 C1/C3 相同的观察任务质量。 | C4 稳定减少 Provider Prompt Token。 | M10 C4 aggregate、quality pairing、Safe Compiler 报告。 |
| C | supported_with_scope | 在本次固定任务范围内，C1-C4 的配对任务成功和 official-test 结果完全一致。 | 已经证明对所有代码任务统计非劣。 | paired quality 与 task-cluster bootstrap。 |
| D | supported | temperature=0 下三个 seed 为确定性技术复现，用于验证结果和基础设施稳定性。 | 三个 seed 是三个独立随机实验样本。 | determinism audit。 |
| E | supported | openEuler 24.03-LTS-SP3 Runner 复现了协议、通信计量、Prompt、候选输出和评测结果。 | Llama 3.1-8B 已在 openEuler VM 本机运行。 | cross-platform comparison 与 platform manifest。 |
| F | supported_limited | State Delta 和 Memory Reference 的通信字节被独立计量。 | StateVector 或 Memory 已被证明单独提升总体任务质量。 | communication breakdown。 |
| G | supported_limited | 系统包含多个逻辑角色和结构化消息流。 | 每个逻辑角色均由一个独立 LLM 实例驱动。 | 架构文档与 runner 调用链。 |

完整机器可读版本见 [claims_matrix.json](claims_matrix.json)。
