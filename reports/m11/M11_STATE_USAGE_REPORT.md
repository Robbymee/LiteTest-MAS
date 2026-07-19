# M11 State Usage Report

## 已证明

M11 保留现有 33-byte `StateVectorV2`，新增 state trace：created、registered、sent、received、resolved、validated 和 used_in_routing。

## 当前任务范围内观察到

mock runtime 中 StateVector 被编码、传输计量、解码和用于 routing trace。

## 尚未证明

SV2 相比 SV1 的真实决策差异尚未通过真实 canary 证明。

## 失败和负结果

若后续 SV4 shuffled state 未触发拒绝或 fallback，不得进入正式实验。

## 安全与泄漏审计

StateVector 不包含 private tests 或 candidate code。

## 与 M10 的关系

不重新设计不兼容 StateVector，不倒写 M9.1 历史结果。
