# M11 应用层 ACK 生产传输协议

V7 将 V6 的独立 ACK 组件接入生产角色 TCP runtime。协议版本固定为：

- `transport_protocol_version`: `m11.tcp_frame.v1`
- `ack_protocol_version`: `m11.application_ack.v1`

ACK 是应用层控制帧，不是 TCP 内核 ACK。ACK 控制帧不再要求 ACK，禁止 ACK-of-ACK。

## ACK policy

默认所有推进角色链的生产数据消息都要求 ACK：

- `ACTION`
- `STATE`
- `MEMORY`
- `ERROR`

以下控制消息不要求 ACK：

- `ACK`
- `HELLO`
- `HELLO_ACK`
- `CAPABILITY_REGISTRATION`
- `REGISTRATION_ACK`
- `SHUTDOWN`
- `SHUTDOWN_ACK`
- `RETRY`
- `RECONNECT`

## message_id

生产 broker 为每个发往角色 worker 的逻辑消息生成稳定 `message_id`，格式为 `broker-{Role}-{monotonic_sequence}`。worker 响应使用 `{agent_id}-response-{monotonic_sequence}`。

同一 live session 内，首次发送、retry、reconnect resend 使用同一 `message_id` 和同一业务 payload bytes。`message_id` 不包含 candidate code、raw response、本地路径、PID 或 socket 端口。

## ACK frame schema

ACK payload 是 UTF-8 JSON，按 key 排序序列化，字段为：

- `ack_protocol_version`
- `frame_type="ACK"`
- `session_id`
- `acked_message_id`
- `sender_role`
- `receiver_role`
- `acked_payload_sha256`
- `status`
- `sequence_or_epoch`

ACK payload 不包含业务 payload 明文。

## pending table

sender 在 `ApplicationAckSession.pending` 中维护待确认消息。每项包含：

- `message_id`
- `session_id`
- `sender`
- `receiver`
- `message_type`
- `payload_sha256`
- `payload`
- `first_send_time`
- `last_send_time`
- `retry_count`
- `connection_epoch`
- `state`

pending table 默认上限为 128。收到 ACK 时必须核对 session、message ID、角色方向和 payload hash。未知、过期或 payload hash 不匹配的 ACK 不能完成 pending 消息。

## duplicate suppression

receiver 使用 live-session dedupe cache，键为 `(session_id, sender_role, message_id)`，默认上限为 512。范围仅声明为同一 live process/session lifetime 内的重复抑制，不声明跨进程崩溃或机器重启的 exactly-once。

## timeout、retry、reconnect

ACK timeout 使用有限重试，默认 `ack_timeout_seconds=1.0`、`max_retries=1`。retry 重发同一 message_id 和同一业务 payload bytes。

reconnect 使用有限尝试，默认 `reconnect_attempt_limit=1`。worker 保持单线程 listener/connection loop；每个连接只有一个 reader。连接断开后，worker 回到 accept，broker 重新连接同一 worker 端口并仅重发未 ACK 的 pending 消息。

## ACK 确认时机

receiver 完成 frame 读取、message_id/payload hash 解析、dedupe 状态记录后发送 ACK。解析失败或 schema 错误不得发送成功 ACK。确定性 fault injection 仅用于 gate，默认生产路径关闭。
