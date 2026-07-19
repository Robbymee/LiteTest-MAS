# M11 Task Family Reaudit

## 已证明

- 任务重审只使用 `datasets/manifests/mbpp_candidate_list.json` 的公开字段。
- 未使用模型成功率、M10 成败、candidate output、official/private tests 或 reference solution。
- Family A 保留为字符串边界/模式/分解与转换。
- Family B 收窄为数组搜索、选择与顺序统计。

## 当前任务范围内观察到

- `within_family_mean_relation=0.6052`
- `within_family_min_relation=0.58`
- `task_family_coherence_valid=true`

## 尚未证明

- 这些 family 的 Memory transfer 会提升质量。

## 失败和负结果

- 旧 Family B 中的 DP/子序列优化任务已从当前候选 family 中移除。

## 安全与泄漏审计

- manifest 不包含 hidden tests 或 candidate code。

## 与 M10 的关系

- M11 task plan 是独立预注册候选，不回写 M10。
