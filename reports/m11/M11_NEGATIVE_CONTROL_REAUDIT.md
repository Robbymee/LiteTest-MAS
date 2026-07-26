# M11 Negative Control Reaudit

## 已证明

- Negative Control 改为标量数值/几何任务，排除了列表核心输入任务。
- `negative_control_max_relation=0.22`
- `negative_control_separation_valid=true`

## 当前任务范围内观察到

- 负对照任务与 Family A/B 的算法标签重叠为 0。

## 尚未证明

- 负对照实验中的 Memory harmful/helpful 差异；真实模型实验尚未执行。

## 失败和负结果

- 旧 negative control 中 `find_even_pair(A)` 和 `count_integer(list1)` 不再作为当前负对照候选。

## 安全与泄漏审计

- 选择过程 result-blind、future-task-blind、hidden-test-free。

## 与 M10 的关系

- 不使用 M10 结果选择或替换任务。
