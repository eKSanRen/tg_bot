# 事件常量（Redis Pub/Sub 渠道名）
# 说明：这些事件名会经过 ZRedis 统一加上前缀（prefix:），请发布与订阅两侧保持同名。

# 向 Telegram 发送通知的事件（消息体为 JSON 字典，至少包含 text，可选 chat_id、parse_mode 等）
NOTIFY_TG_SEND = 'events.notify_tg_send'

# TG机器人接收到消息的事件（转发给Redis订阅者处理）
TG_MESSAGE_RECEIVED = 'events.tg_message_received'

# TG机器人接收到指令消息的事件
TG_COMMAND_RECEIVED = 'events.tg_command_received'

__all__ = [
    'NOTIFY_TG_SEND',
    'TG_MESSAGE_RECEIVED',
    'TG_COMMAND_RECEIVED',
]