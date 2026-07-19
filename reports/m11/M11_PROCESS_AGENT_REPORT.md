# M11 Process Agent Report

## 已证明

`runtime/agent_worker.py` 在 worker 进程内调用 `backend.generate()`；`runtime/agent_broker.py` 只负责启动进程、发送公开 prompt 和收集 trace。

## 仅 Mock 证明

`tests/m11/test_process_agent_runtime.py` 证明 Planner、Retriever、Solver、Critic、Summarizer 可在 5 个独立 OS 进程中产生唯一 request_id。

## 尚未证明

真实 llama.cpp provider request 尚未在 worker 进程中执行。

## 失败和负结果

无。

## 安全与泄漏审计

Broker 不代表 Agent 集中调用模型。

## 与 M10 的关系

M10 逻辑角色不倒写为独立进程 Agent。
