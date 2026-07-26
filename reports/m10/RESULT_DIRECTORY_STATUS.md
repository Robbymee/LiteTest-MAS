# M10 结果目录状态

| 目录 | 状态 | 用途 |
| --- | --- | --- |
| `runs/m10/formal_cross_dataset_240_20260719/` | active formal | Windows 240 条正式结果。 |
| `runs/m10/openeuler_formal_cross_dataset_240_20260720/` | active reproduction | openEuler Runner 240 条复现结果。 |
| `runs/m10/mbpp_preformal_3seed_20260719_v2/` | archived | 有效 MBPP 三 seed 预正式。 |
| `runs/m10/mbpp_preformal_3seed_20260719/` | invalid | `_v1` 作废诊断，不纳入正式聚合。 |
| `runs/m10/humanevalplus_canary_seed42_20260719/` | canary | HumanEval+ H1 门控。 |
| `runs/m10/humanevalplus_sequence_seed42_20260719/` | canary | HumanEval+ H2 门控。 |
| `runs/m10/real_sequence_seed42_*` | archived/diagnostic | M10 开发阶段 canary 和修复验证。 |
| `runs/m10/counterfactual_*` | diagnostic | C4 反事实消融诊断。 |

release manifest 只收录 active formal 和 active reproduction 目录及其公开比较结果。
