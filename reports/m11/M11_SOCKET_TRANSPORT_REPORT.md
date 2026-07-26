# M11 Socket Transport Report

## 已证明

`TcpSocketTransport` 使用 AF_INET loopback socket，发送端循环调用 `socket.send()`，接收端使用 `read_exact()`，并比较 `actual_bytes_written` 与 `actual_bytes_read`。

## 仅 Mock 证明

Windows socket gate 使用 synthetic payload，不调用模型。

## 尚未证明

ACK/retry/reconnect 已有字段和基础 reconnect fixture，但完整协议级 ACK/retry/reconnect 状态机尚未冻结。

## 失败和负结果

Unix socket 未在 openEuler 执行。

## 安全与泄漏审计

指标命名限定为 application-layer bytes。

## 与 M10 的关系

不同于 M10 的进程内序列化估算。
