# M11 Codec Decision

## 已证明

首选 codec 为 Canonical CBOR，fallback 为 MessagePack ordered map。

## 仅 Mock 证明

无。

## 尚未证明

当前 Windows 环境未安装 `cbor2` 或 `msgpack`，openEuler 也未验证同版本 wheel，因此 codec 未冻结。

## 失败和负结果

按预注册规则，CBOR/MessagePack 均不可用时必须停止，不自行实现不完整 CBOR，不创建 M11 freeze。

## 安全与泄漏审计

UTF-8 JSON 不允许被称为冻结二进制协议。

## 与 M10 的关系

M10 结果不受影响。
