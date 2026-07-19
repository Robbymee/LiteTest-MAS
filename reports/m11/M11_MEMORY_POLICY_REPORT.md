# M11 Memory Policy Report

## 已证明

`experiments/m11/memory_policy.json` 固定了 lexical/family/tag/state weights、confidence threshold、top-k、MMR、TTL、token/byte budget、conflict policy 和 future-task blindness。

## 仅 Mock 证明

Memory gate 由单元测试验证。

## 尚未证明

Memory 尚未由真实模型任务生成。

## 失败和负结果

无。

## 安全与泄漏审计

Memory writer 拒绝 private/official/candidate/raw 内容。

## 与 M10 的关系

M11 Memory 来源升级，不倒写 M10。
