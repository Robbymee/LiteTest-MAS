# LiteTest-MAS 项目说明

LiteTest-MAS 是一个轻量级多角色代码任务实验平台，用于研究结构化 Agent 通信、状态增量、共享记忆和安全评测边界。

## 快速入口

- 总体架构：[docs/项目总体设计.md](docs/项目总体设计.md)
- M10 通信效率报告：[reports/m10/M10通信效率实验报告.md](reports/m10/M10通信效率实验报告.md)
- M10 跨平台复现报告：[reports/m10/M10跨平台复现报告.md](reports/m10/M10跨平台复现报告.md)
- 最终技术报告：[reports/final/FINAL_TECHNICAL_REPORT.md](reports/final/FINAL_TECHNICAL_REPORT.md)
- Claims Matrix：[reports/final/CLAIMS_MATRIX.md](reports/final/CLAIMS_MATRIX.md)
- 复现说明：[reports/final/REPRODUCIBILITY.md](reports/final/REPRODUCIBILITY.md)

## 5 分钟快速运行

默认命令只运行测试、审计和公开结果重建，不会重新发送 240 条模型请求：

```bash
python -m pip install -r requirements.txt
python -m pytest tests -q
python scripts/verify_m10_public_results.py
python scripts/audit_final_delivery.py
```

Windows PowerShell：

```powershell
.\scripts\reproduce_m10_windows.ps1
```

openEuler Runner：

```bash
bash scripts/reproduce_m10_openeuler.sh
```

真实 LLM 复跑需要显式传入 `--run-llm-experiment`，并提供相同模型 artifact、tokenizer 和 OpenAI-compatible 服务；脚本不会覆盖已有正式目录。

## 架构概览

系统包含 Planner、Retriever、Executor、Summarizer 等逻辑角色和结构化消息流。Agent 是逻辑职责，不表示每个角色都由独立 LLM 实例驱动。

核心模块：

- `agents/`：逻辑角色与协作事件。
- `protocol/`：Text、Protocol V1、CompactProtocol V2/V3、Session Registry 与短引用。
- `state/`：StateVector Full/Delta。
- `memory/`：SharedMemory 与 GatedSharedMemory。
- `runtime/`：Prompt Compiler、Safe Fallback、运行时编排。
- `experiments/`：M9/M9.1/M10 runner、Spec 与审计入口。
- `scripts/`：公开聚合、图表、复现和最终交付审计。

## Windows 与 openEuler Runner 支持

Windows 正式实验和 openEuler Runner 复现均已完成。openEuler 表述必须准确：本项目完成的是 “openEuler Runner reproduction using the same remote llama.cpp model service”。openEuler VM 没有本地加载 GGUF，因此不能写成 “Native Llama 3.1-8B inference on openEuler”。

## 实验摘要

M9 是原始主实验；M9.1 是更严格的公开复现实验；M10 聚焦 CompactProtocol V3 的通信效率。

M10 使用固定 MBPP + HumanEval+ 20 个唯一任务、C1-C4 四组、seeds 42/43/44、temperature=0，共 240 条 Windows 正式记录，并在 openEuler 24.03-LTS-SP3 Runner 环境完成 240 条复现。

| Group | Pooled Wire Bytes | Wire saving vs C1 | Provider Prompt Token | Completion Token | Task success | Official tests |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| C1 Text baseline | 105282 | baseline | 11250 | 2241 | 42/60 | 93/123 |
| C2 JSON protocol | 84264 | 19.96% | 11250 | 2241 | 42/60 | 93/123 |
| C3 CompactProtocol V3 | 35388 | 66.39% | 11250 | 2241 | 42/60 | 93/123 |
| C4 Safe Compiler 消融 | 35148 | 66.62% | 11250 | 2241 | 42/60 | 93/123 |

Windows/openEuler Runner agreement：

- Wire Bytes relative difference: `0.0`
- Prompt Token relative difference: `0.0`
- candidate agreement: `1.0`
- task success agreement: `1.0`
- official result agreement: `1.0`

## M9 / M9.1 / M10 的区别

- M9：原始多配置主实验，作为历史正式基线。
- M9.1：严格公开记录、冻结 Spec、独立 verifier 和 openEuler 正式复现。
- M10：通信效率实验，区分 M10-A 通信编码对照和 M10-B 端到端消融；不能把 Wire Bytes saving 写成模型 Token saving。

## 复现命令

公开结果重建：

```bash
python scripts/verify_m10_public_results.py
python scripts/build_m10_figures.py --aggregate runs/m10/formal_cross_dataset_240_20260719/aggregate.json --output-dir reports/m10/formal-cross-dataset-figures-20260719
python scripts/compare_m10_platform_results.py --windows-dir runs/m10/formal_cross_dataset_240_20260719 --openeuler-dir runs/m10/openeuler_formal_cross_dataset_240_20260720 --output runs/m10/cross_platform_comparison_20260720.json
```

真实模型复跑见 [reports/final/REPRODUCIBILITY.md](reports/final/REPRODUCIBILITY.md)。

## 安全边界

private tests、candidate code、raw response、canonical solution、private traceback、凭据、用户名和本地绝对路径不得进入 Agent Prompt、公开记录、Dashboard 或报告。公开产物只保留脱敏指标、哈希、聚合结果和审计状态。

## 已知限制

- 三个 seed 在 temperature=0 下是确定性技术复现，不是三个独立随机样本。
- C4 当前不声明稳定节省 Provider Prompt Token。
- StateVector 和 Memory 的通信字节被独立计量，但未证明单独提升总体质量。
- openEuler VM 未本机加载 Llama 3.1-8B GGUF；本机推理需更高内存环境。
- 当前结论只覆盖固定任务、固定模型 artifact 和固定推理设置。

## 目录结构

```text
agents/        逻辑角色
protocol/      CompactProtocol 与 registry
state/         StateVector
memory/        SharedMemory / GatedSharedMemory
runtime/       Prompt 编译和运行时
experiments/   M9/M9.1/M10 runner 和 Spec
scripts/       审计、聚合、复现脚本
reports/       技术报告和实验报告
release/       最终公开 manifest 与审计摘要
```

## 许可证

参见仓库中的许可证文件；第三方数据集、模型和工具遵循各自许可证与使用政策。
