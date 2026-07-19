# M11 Codec Resolution

## 已证明

- Windows 环境已验证 `cbor2==5.6.5` 可执行 canonical CBOR 编码。
- Windows golden vectors 已生成到 `runs/m11/stage2_5_windows_codec_vectors_20260720/codec_golden_vectors.json`。
- `protocol/codec/codec_manifest.json` 将正式候选记录为 `canonical_cbor`，但 `codec_frozen=false`。

## 当前任务范围内观察到

- 本轮选择 Canonical CBOR 作为候选 Codec。
- 离线 wheel bundle 已准备在 `release/private/m11_codec_wheels/`，manifest 记录 wheel SHA256。

## 尚未证明

- openEuler CPython 3.11 x86_64 安装可用性。
- Windows/openEuler golden vector encoded SHA256 完全一致。

## 失败和负结果

- `codec_cross_platform_match=false`，因此不得 Freeze。

## 安全与泄漏审计

- Codec bundle 不包含模型、tokenizer、凭据、SSH 配置、candidate code 或 private tests。

## 与 M10 的关系

- Codec 决策仅用于 M11，不改变 M10 V3 结果或解释。
