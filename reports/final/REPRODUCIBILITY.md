# M10 公开复现说明

默认复现只重建公开聚合、审计和图表，不重新发送模型请求。

## Windows

```powershell
.\scripts\reproduce_m10_windows.ps1
```

## openEuler Runner

```bash
bash scripts/reproduce_m10_openeuler.sh
```

openEuler 脚本支持远程 OpenAI-compatible API。Runner 和模型服务可以分离；当前正式复现采用远程 llama.cpp 服务。本机模型部署属于可选模式，不能把远程服务描述成本机推理。

## 真实 LLM 复跑

只有显式传入 `--run-llm-experiment` 才会重新发送模型请求。复跑需要：

- formal freeze `87258a0841bce3eb10e0feea71412ac37d91710d`
- 相同 task plan hash
- 相同 tokenizer metadata hash
- 相同模型 artifact
- 不覆盖已有正式结果目录

复跑会产生模型推理开销，并可能因硬件/backend 差异导致 latency 或 candidate 差异。
