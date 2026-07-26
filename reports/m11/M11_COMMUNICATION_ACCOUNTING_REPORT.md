# M11 Communication Accounting Report

## 已证明

`CommunicationLedger` 将 Agent Text Token、Wire Bytes、LLM-visible Prompt Token、Provider Prompt Token 和 Completion Token 分开记录。

## 当前任务范围内观察到

`protocol_total_bytes = sum(receipt.total_bytes_written + ack_bytes + retry_bytes)` 可由 golden fixture 验证。

## 尚未证明

没有 pcap 时不得称为 Ethernet/TCP/IP 全链路报文字节，只能称 application-layer transmitted bytes。

## 失败和负结果

无。

## 安全与泄漏审计

ledger 不记录 raw response 或 candidate code。

## 与 M10 的关系

M11 继续禁止将 Wire Bytes saving 写成 Token saving。
