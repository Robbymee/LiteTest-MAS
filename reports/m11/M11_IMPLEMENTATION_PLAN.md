# M11 Implementation Plan

## 已证明

阶段 0 审计已确认需要新增独立 M11 runtime，不修改 M10 formal freeze。

## 当前任务范围内观察到

阶段顺序：

1. 阶段 0：Current-system 真实性审计。
2. 阶段 1：离线实现与单元测试。
3. 阶段 2：mock provider + 故障注入门控。
4. 阶段 3：真实模型最小 canary。
5. 阶段 4：单 seed 十任务 exploratory causal experiments。

## 尚未证明

真实 socket、CBOR/MessagePack codec、Linux namespace sandbox 和真实模型 canary 尚未完成。

## 失败和负结果

如果阶段 2 未通过，不得进入真实 canary。

## 安全与泄漏审计

任务、Memory 阈值、检索阈值和消融规则必须在真实模型运行前 freeze。

## 与 M10 的关系

复用 M10 的严格统计口径和脱敏边界，但 M11 输出目录独立为 `runs/m11/`、`reports/m11/`、`evaluation/m11/`、`tests/m11/`。
