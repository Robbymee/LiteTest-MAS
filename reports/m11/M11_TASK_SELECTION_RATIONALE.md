# M11 Task Selection Rationale

## 已证明

`experiments/m11/related_task_manifest.json` 和 `experiments/m11/negative_control_manifest.json` 只包含公开字段和预注册标签。

## 当前任务范围内观察到

Family A 覆盖字符串边界、模式匹配和文本处理；Family B 覆盖列表、序列过滤和聚合；Negative Control 使用不同算法族。

## 尚未证明

这些占位 task_id 在真实数据集中的最终映射还需在 freeze 前由公开 manifest 绑定到真实 MBPP/HumanEval+ task_id。

## 失败和负结果

当前未运行模型，未根据成功率反向挑任务。

## 安全与泄漏审计

未使用 official/private tests、reference solution 或历史模型输出。

## 与 M10 的关系

M11 任务族独立于 M10 正式聚合，不覆盖 M10 records。
