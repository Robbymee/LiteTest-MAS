# M11 openEuler Offline Gate Instructions

## 已证明

- 已生成可复制到 openEuler 的离线门控包：`release/private/m11_openeuler_gate_bundle/`。
- 包归档为 `release/private/m11_openeuler_gate_bundle_20260720.tar.gz`。

## 当前任务范围内观察到

- 当前 Windows 环境没有 openEuler runner 访问通道，因此 openEuler gate 未执行。

## 尚未证明

- openEuler Codec parity。
- openEuler Unix Socket gate。
- openEuler Sandbox capability level。

## 失败和负结果

- `openeuler_offline_gate_valid=false`。

## 安全与泄漏审计

- 离线包不得包含模型权重、tokenizer 权重、credentials、SSH 配置、raw candidate、private tests、Windows 用户路径或 IP 地址。

## 与 M10 的关系

- openEuler gate 只服务 M11 Freeze 条件，不改变 M10 复现结论。

## 执行命令

```bash
tar -xzf m11_openeuler_gate_bundle_20260720.tar.gz
cd m11_openeuler_gate_bundle
bash run_openeuler_gate.sh
```
