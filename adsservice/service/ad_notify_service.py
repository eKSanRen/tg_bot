import logging

from .base import *
from const import NOTIFY_TG_SEND, TG_MESSAGE_RECEIVED, TG_COMMAND_RECEIVED
from tg_bot import TelegramBot
from telegram import Update
from telegram.ext import ContextTypes

class AdNotifyService(BaseService):
    """
    双向 Telegram 通知服务：
    1. 监听 Redis 事件并转发到 Telegram（原有功能）
    2. 监听 Telegram 消息并转发到 Redis（新增功能）

    Redis -> TG 订阅频道：events.notify_tg_send
    TG -> Redis 发布频道：events.tg_message_received, events.tg_command_received

    发布方请发送 JSON，如：
    {
        "text": "消息内容",           # 必填
        "chat_id": 123456789,        # 可选，不传则使用 TELEGRAM_CHAT_ID
        "parse_mode": "HTML",       # 可选
        "disable_web_page_preview": true  # 可选
    }
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._subscription_id: str | None = None
        self._tg_bot: TelegramBot | None = None
        self._tg_listening_started = False

    async def handle(self, *args, **kwargs):
        # 异步场景下启动监听
        self.start_listening()

    def go(self, *args, **kwargs):
        # 同步场景下启动监听，返回订阅ID
        subscription_id = self.start_listening()
        # 启动TG消息监听
        self.start_tg_listening()
        return subscription_id

    # ------------------- Redis 订阅 -------------------
    def start_listening(self) -> str:
        """开始订阅 Telegram 通知事件。"""
        if self._subscription_id:
            # 如果已有订阅且仍然活跃，直接返回
            active = self.get_active_subscriptions()
            if self._subscription_id in active:
                return self._subscription_id
            # 否则清理旧的订阅ID
            self._subscription_id = None

        # 开始订阅消息
        sub_id = self.subscribe_channel(
            channel=NOTIFY_TG_SEND,
            message_handler=self._on_notify_tg,
            thread_name='notify_tg_send_listener'
        )
        self._subscription_id = sub_id
        logging.info('AdNotifyService 已开始监听 Telegram 通知事件', extra={
            'channel': NOTIFY_TG_SEND,
            'subscription_id': sub_id
        })
        return sub_id

    def stop_listening(self):
        """停止订阅。"""
        if self._subscription_id:
            try:
                self.unsubscribe_channel(self._subscription_id)
            finally:
                logging.info('AdNotifyService 已停止监听', extra={'subscription_id': self._subscription_id})
                self._subscription_id = None

    # ------------------- 消息处理 -------------------
    def _on_notify_tg(self, message: dict):
        """
        处理来自 Redis 的通知消息并发送到 Telegram。
        :param message: 订阅器已解析好的字典。
        """
        try:
            # 懒加载 TelegramBot，避免在未配置 token 时提前报错
            if self._tg_bot is None:
                # 注释掉原来的代码，避免token错误
                # self._tg_bot = TelegramBot(token='8267664339:AAHU0iAzQCfCwCLhy9qPsc2S20Lc8Yc9JmI', default_chat_id='-4866891764')
                logging.warning("Telegram token未配置，跳过Telegram消息发送")
                return
        except Exception as e:
            logging.error('初始化 TelegramBot 失败，请检查 TELEGRAM_BOT_TOKEN/CHAT_ID 配置', extra={
                'error': str(e),
                'message': message
            }, exc_info=True)
            return

        text = message.get('text') or message.get('message')
        if not text:
            logging.warning('收到的 Telegram 通知消息缺少 text 字段，已忽略', extra={'received_data': message})
            return

        chat_id = message.get('chat_id')
        parse_mode = message.get('parse_mode')
        disable_preview = message.get('disable_web_page_preview')

        try:
            # 使用 TelegramBot 的发送方法，确保应用频率限制和重试机制
            self._tg_bot.send_text(
                text=text,
                chat_id=chat_id,
                parse_mode=parse_mode,
                disable_web_page_preview=disable_preview,
            )

            logging.info('Telegram 通知已发送', extra={
                'chat_id': chat_id or 'DEFAULT',
                'text': text,
                'parse_mode': parse_mode,
                'length': len(text)
            })
        except Exception as e:
            # 对于发送失败的消息，记录详细错误信息
            error_msg = f'发送 Telegram 通知失败: {type(e).__name__}: {str(e)}'
            logging.error(error_msg, extra={
                'error_type': type(e).__name__,
                'error_message': str(e),
                'chat_id': chat_id,
                'message_length': len(text),
                'request_data': message
            }, exc_info=True)

            # 可以在这里实现消息队列备份机制
            # 例如：将失败的消息保存到数据库或文件中，稍后重试

    # ------------------- TG 消息监听 -------------------
    def start_tg_listening(self):
        """启动 Telegram 消息监听"""
        if self._tg_listening_started:
            logging.info('Telegram 消息监听已启动，跳过重复启动')
            return

        try:
            # 初始化 TelegramBot
            # 注释掉原来的代码，避免token错误
            # if self._tg_bot is None:
            #     self._tg_bot = TelegramBot(token='8267664339:AAHU0iAzQCfCwCLhy9qPsc2S20Lc8Yc9JmI', default_chat_id='-4866891764')
            
            # 如果没有配置Telegram token，则跳过监听
            if self._tg_bot is None:
                logging.warning("Telegram token未配置，跳过Telegram消息监听")
                return
                
            # 注册命令处理器
            self._tg_bot.register_command('start', self._on_start_command)
            self._tg_bot.register_command('help', self._on_help_command)
            self._tg_bot.register_command('status', self._on_status_command)
            self._tg_bot.register_command('ping', self._on_ping_command)
            self._tg_bot.register_command('ads_check_camp', self._on_ads_check_camp)

            # 注册文本消息处理器
            self._tg_bot.register_text_handler(self._on_text_message)

            # 开始轮询
            self._tg_bot.start_polling()
            self._tg_listening_started = True

            logging.info('Telegram 消息监听已启动', extra={
                'default_chat_id': self._tg_bot.default_chat_id if self._tg_bot else 'None'
            })

        except Exception as e:
            logging.error('启动 Telegram 消息监听失败', extra={
                'error': str(e)
            }, exc_info=True)

    def stop_tg_listening(self):
        """停止 Telegram 消息监听"""
        if self._tg_bot and self._tg_listening_started:
            try:
                self._tg_bot.stop()
                self._tg_listening_started = False
                logging.info('Telegram 消息监听已停止')
            except Exception as e:
                logging.error('停止 Telegram 消息监听失败', extra={
                    'error': str(e)
                }, exc_info=True)

    # ------------------- TG 消息处理器 -------------------
    def _on_start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """处理 /start 命令"""
        try:
            user_info = self._extract_user_info(update)
            command_data = {
                'command': 'start',
                'user_info': user_info,
                'message_id': update.message.message_id,
                'timestamp': update.message.date.timestamp()
            }

            # 发布到Redis
            self.publish_message(TG_COMMAND_RECEIVED, command_data)

            # 回复用户
            self._tg_bot.send_text(
                text="🤖 广告通知机器人已启动！\n\n可用命令：\n/help - 查看帮助\n/status - 查看状态\n/ping - 测试连接",
                chat_id=update.effective_chat.id
            )

            logging.info('处理 /start 命令', extra=command_data)

        except Exception as e:
            logging.error('处理 /start 命令失败', extra={'error': str(e)}, exc_info=True)

    def _on_help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """处理 /help 命令"""
        try:
            user_info = self._extract_user_info(update)
            command_data = {
                'command': 'help',
                'user_info': user_info,
                'message_id': update.message.message_id,
                'timestamp': update.message.date.timestamp()
            }

            # 发布到Redis
            self.publish_message(TG_COMMAND_RECEIVED, command_data)

            help_text = """
🤖 广告通知机器人帮助

📋 可用命令：
/start - 启动机器人
/help - 显示此帮助信息
/status - 查看服务状态
/ping - 测试机器人连接

📝 功能说明：
• 接收并转发广告系统通知
• 支持双向消息传递
• 自动处理命令和文本消息

💬 发送任意文本消息将被转发到系统处理。
            """

            self._tg_bot.send_text(text=help_text.strip(), chat_id=update.effective_chat.id)

            logging.info('处理 /help 命令', extra=command_data)

        except Exception as e:
            logging.error('处理 /help 命令失败', extra={'error': str(e)}, exc_info=True)

    def _on_status_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """处理 /status 命令"""
        try:
            user_info = self._extract_user_info(update)
            command_data = {
                'command': 'status',
                'user_info': user_info,
                'message_id': update.message.message_id,
                'timestamp': update.message.date.timestamp()
            }

            # 发布到Redis
            self.publish_message(TG_COMMAND_RECEIVED, command_data)

            # 获取系统状态
            active_subscriptions = self.get_active_subscriptions()
            status_text = f"""
🟢 广告通知服务状态

📡 Redis 连接：正常
🤖 TG 监听：{'启动' if self._tg_listening_started else '未启动'}
📨 活跃订阅：{len(active_subscriptions)} 个

订阅详情：
{chr(10).join([f"• {sub_id}: {thread_name}" for sub_id, thread_name in active_subscriptions.items()]) if active_subscriptions else "无活跃订阅"}
            """

            self._tg_bot.send_text(text=status_text.strip(), chat_id=update.effective_chat.id)

            logging.info('处理 /status 命令', extra=command_data)

        except Exception as e:
            logging.error('处理 /status 命令失败', extra={'error': str(e)}, exc_info=True)

    def _on_ping_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """处理 /ping 命令"""
        try:
            user_info = self._extract_user_info(update)
            command_data = {
                'command': 'ping',
                'user_info': user_info,
                'message_id': update.message.message_id,
                'timestamp': update.message.date.timestamp()
            }

            # 发布到Redis
            self.publish_message(TG_COMMAND_RECEIVED, command_data)

            self._tg_bot.send_text(text="🏓 Pong! 机器人运行正常。", chat_id=update.effective_chat.id)

            logging.info('处理 /ping 命令', extra=command_data)

        except Exception as e:
            logging.error('处理 /ping 命令失败', extra={'error': str(e)}, exc_info=True)

    def _on_ads_check_camp(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """处理 /ads_check_camp 命令"""
        try:
            user_info = self._extract_user_info(update)
            command_data = {
                'command': 'ping',
                'user_info': user_info,
                'message_id': update.message.message_id,
                'timestamp': update.message.date.timestamp()
            }

            # 发布到Redis
            self.publish_message(TG_COMMAND_RECEIVED, command_data)

            self._tg_bot.send_text(text="🏓 Pong! 机器人运行正常。", chat_id=update.effective_chat.id)

            logging.info('处理 /ping 命令', extra=command_data)

        except Exception as e:
            logging.error('处理 /ping 命令失败', extra={'error': str(e)}, exc_info=True)

    def _on_text_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """处理文本消息"""
        try:
            user_info = self._extract_user_info(update)
            message_data = {
                'text': update.message.text,
                'user_info': user_info,
                'message_id': update.message.message_id,
                'timestamp': update.message.date.timestamp(),
                'chat_id': update.effective_chat.id
            }

            # 发布到Redis
            self.publish_message(TG_MESSAGE_RECEIVED, message_data)

            # 简单回复确认收到
            self._tg_bot.send_text(
                text=f"✅ 已收到消息：{update.message.text[:50]}{'...' if len(update.message.text) > 50 else ''}",
                chat_id=update.effective_chat.id
            )

            logging.info('处理文本消息', extra={
                'text_length': len(update.message.text),
                'user_info': user_info
            })

        except Exception as e:
            logging.error('处理文本消息失败', extra={'error': str(e)}, exc_info=True)

    def _extract_user_info(self, update: Update) -> dict:
        """提取用户信息"""
        user = update.effective_user
        chat = update.effective_chat

        return {
            'user_id': user.id if user else None,
            'username': user.username if user else None,
            'first_name': user.first_name if user else None,
            'last_name': user.last_name if user else None,
            'chat_id': chat.id if chat else None,
            'chat_type': chat.type if chat else None,
            'chat_title': chat.title if chat else None,
        }

    def _extract_chat_info(self, update: Update) -> dict:
        """提取指令参数"""
        chat = update.message.text,
        return {
            'chat_id': chat.id if chat else None,
            'chat_type': chat.type if chat else None,
            'chat_title': chat.title if chat else None,
        }


    def cleanup(self):
        """清理资源"""
        super().cleanup()
        self.stop_listening()
        self.stop_tg_listening()