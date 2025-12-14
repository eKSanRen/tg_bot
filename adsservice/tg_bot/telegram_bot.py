# -*- coding: utf-8 -*-
"""
TelegramBot: 对 python-telegram-bot (v22.x) 的轻量封装，提供：
- 初始化（从参数或环境变量 TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID 读取）
- 按 chat_id 发送文本/图片/文件
- 注册指令与文本消息处理器，支持按 chat_id 过滤
- 启动/停止长轮询（polling）以接收消息

注意：
- v22 版本方法均为异步，本封装在发送类方法中内部使用 asyncio.run 以便在同步上下文调用。
- 若你已经在一个运行中的异步事件循环内调用发送方法，请使用 async_* 方法或自行 await。
"""

from __future__ import annotations

import os
import threading
import asyncio
import time
import logging
from collections import deque
from typing import Callable, Optional, Union, Iterable
from queue import Queue, Empty

from telegram import Bot, Update
from telegram.ext import (
    Application, ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
)
from telegram.error import RetryAfter, TelegramError


class TelegramBot:
    def __init__(
        self,
        token: Optional[str] = None,
        default_chat_id: Optional[Union[int, str]] = None,
        drop_pending_updates: bool = True,
    ) -> None:
        """
        :param token: 机器人 Token，默认从环境变量 TELEGRAM_BOT_TOKEN 读取
        :param default_chat_id: 默认的 chat_id（可选），默认从环境变量 TELEGRAM_CHAT_ID 读取
        :param drop_pending_updates: 启动轮询时是否丢弃积压的未处理更新
        """
        self.token = token or os.getenv("TELEGRAM_BOT_TOKEN")
        if not self.token:
            raise ValueError("TelegramBot 初始化失败：未提供 token，且未设置环境变量 TELEGRAM_BOT_TOKEN")

        self.default_chat_id: Optional[Union[int, str]] = (
            default_chat_id if default_chat_id is not None else os.getenv("TELEGRAM_CHAT_ID")
        )
        # 环境变量读出来是字符串，尽量转为 int
        if isinstance(self.default_chat_id, str) and self.default_chat_id.isdigit():
            self.default_chat_id = int(self.default_chat_id)

        self.drop_pending_updates = drop_pending_updates

        # 应用与原始 Bot
        self.application: Application = ApplicationBuilder().token(self.token).build()
        self.bot: Bot = self.application.bot

        # 轮询线程
        self._poll_thread: Optional[threading.Thread] = None
        self._poll_started = False
        self._poll_stop_event = threading.Event()  # 停止事件

        # 持久事件循环（用于发送消息，避免重复 asyncio.run 导致的 loop 关闭问题）
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._loop_thread: Optional[threading.Thread] = None
        self._initialized = False
        self._init_lock = threading.Lock()

        # 频率限制相关
        self._rate_limit_queue = deque()
        self._rate_limit_lock = threading.Lock()
        # 群组消息限制更严格：2秒1条（30条/分钟）
        # Telegram群组实际限制约为20条/分钟，我们用30条/分钟更安全
        self._min_interval = 2.0  # 每条消息间隔2秒
        self._retry_after_until = 0  # RetryAfter限制的结束时间
        self._last_send_time = 0  # 上次发送时间

        # 全局消息队列（解决并发发送问题）
        self._message_queue: Queue = Queue()
        self._queue_worker_thread: Optional[threading.Thread] = None
        self._queue_worker_running = False
        self._start_queue_worker()

    # ------------------------------ 消息队列工作线程 ------------------------------
    def _start_queue_worker(self) -> None:
        """启动消息队列工作线程"""
        if self._queue_worker_running:
            return

        self._queue_worker_running = True

        def _worker():
            """消息队列工作线程，顺序处理所有发送任务"""
            logging.info('Telegram 消息队列工作线程已启动')
            while self._queue_worker_running:
                try:
                    # 从队列获取消息（超时1秒，避免阻塞停止信号）
                    try:
                        task = self._message_queue.get(timeout=1.0)
                    except Empty:
                        continue

                    if task is None:  # 停止信号
                        break

                    # 解包任务
                    send_func, result_holder = task

                    try:
                        # 应用频率限制
                        self._rate_limit_check()
                        # 执行发送
                        result = send_func()
                        result_holder['result'] = result
                        result_holder['success'] = True
                    except Exception as e:
                        result_holder['exception'] = e
                        result_holder['success'] = False
                        logging.error(f'消息队列工作线程发送失败: {e}')
                    finally:
                        result_holder['event'].set()  # 通知发送完成
                        self._message_queue.task_done()

                except Exception as e:
                    logging.error(f'消息队列工作线程异常: {e}', exc_info=True)

            logging.info('Telegram 消息队列工作线程已停止')

        self._queue_worker_thread = threading.Thread(target=_worker, name="tg-queue-worker", daemon=True)
        self._queue_worker_thread.start()

    def _stop_queue_worker(self) -> None:
        """停止消息队列工作线程"""
        if not self._queue_worker_running:
            return

        self._queue_worker_running = False
        self._message_queue.put(None)  # 发送停止信号

        if self._queue_worker_thread and self._queue_worker_thread.is_alive():
            self._queue_worker_thread.join(timeout=5.0)
            if self._queue_worker_thread.is_alive():
                logging.warning('消息队列工作线程未能在5秒内停止')

    def _enqueue_send(self, send_func, timeout: float = 60) -> any:
        """将发送任务加入队列并等待结果"""
        result_holder = {
            'result': None,
            'exception': None,
            'success': False,
            'event': threading.Event()
        }

        # 加入队列
        self._message_queue.put((send_func, result_holder))

        # 等待完成
        if not result_holder['event'].wait(timeout=timeout):
            raise TimeoutError(f'消息发送超时（{timeout}秒）')

        # 检查结果
        if not result_holder['success']:
            raise result_holder['exception']

        return result_holder['result']

    # ------------------------------ 发送消息（同步便捷方法） ------------------------------
    def _ensure_loop(self) -> None:
        if self._loop and self._loop.is_running():
            return
        loop = asyncio.new_event_loop()
        def _run_loop(l: asyncio.AbstractEventLoop):
            asyncio.set_event_loop(l)
            l.run_forever()
        t = threading.Thread(target=_run_loop, args=(loop,), name="tg-bot-loop", daemon=True)
        t.start()
        self._loop = loop
        self._loop_thread = t

    def _ensure_initialized(self) -> None:
        if self._initialized:
            return
        with self._init_lock:
            if self._initialized:
                return
            self._ensure_loop()
            # 在持久循环上初始化 Bot（创建 HTTP 客户端等资源）
            fut = asyncio.run_coroutine_threadsafe(self.bot.initialize(), self._loop)
            fut.result(timeout=20)
            self._initialized = True

    def _run(self, coro, timeout: float = 30):
        self._ensure_initialized()
        fut = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return fut.result(timeout=timeout)

    def _rate_limit_check(self) -> None:
        """检查并应用频率限制，确保不超过 Telegram API 的限制（固定间隔策略）"""
        with self._rate_limit_lock:
            current_time = time.time()

            # 检查是否还在 RetryAfter 限制期内
            if current_time < self._retry_after_until:
                wait_time = self._retry_after_until - current_time
                logging.warning(f'Telegram RetryAfter 限制生效中，等待 {wait_time:.1f} 秒')
                time.sleep(wait_time)
                current_time = time.time()

            # 确保与上次发送间隔至少 _min_interval 秒
            if self._last_send_time > 0:
                time_since_last = current_time - self._last_send_time
                if time_since_last < self._min_interval:
                    wait_time = self._min_interval - time_since_last
                    logging.debug(f'频率限制：等待 {wait_time:.3f} 秒')
                    time.sleep(wait_time)
                    current_time = time.time()

            # 更新上次发送时间
            self._last_send_time = current_time

    def _handle_retry_after(self, retry_after_seconds: float) -> None:
        """处理 Telegram 的 RetryAfter 响应"""
        with self._rate_limit_lock:
            # 设置 RetryAfter 结束时间（添加缓冲时间）
            buffer_time = 2.0  # 额外缓冲2秒
            self._retry_after_until = time.time() + retry_after_seconds + buffer_time
            logging.warning(f'收到 Telegram RetryAfter 限制: {retry_after_seconds}秒，设置限制至 {self._retry_after_until}')

    async def _async_rate_limit_check(self) -> None:
        """异步版本的频率限制检查"""
        with self._rate_limit_lock:
            current_time = time.time()

            # 清理超过1秒的旧记录
            while self._rate_limit_queue and current_time - self._rate_limit_queue[0] > 1.0:
                self._rate_limit_queue.popleft()

            # 如果当前1秒内的消息数量已达到限制，则等待
            if len(self._rate_limit_queue) >= self._max_messages_per_second:
                # 计算需要等待的时间
                oldest_time = self._rate_limit_queue[0]
                wait_time = 1.0 - (current_time - oldest_time)
                if wait_time > 0:
                    await asyncio.sleep(wait_time)
                    current_time = time.time()
                    # 重新清理队列
                    while self._rate_limit_queue and current_time - self._rate_limit_queue[0] > 1.0:
                        self._rate_limit_queue.popleft()

            # 记录当前消息时间
            self._rate_limit_queue.append(current_time)

    async def async_send_text(
        self,
        text: str,
        chat_id: Optional[Union[int, str]] = None,
        parse_mode: Optional[str] = None,
        disable_web_page_preview: Optional[bool] = None,
    ) -> None:
        """异步发送文本消息（用于已在异步上下文中的调用）。"""
        cid = chat_id or self.default_chat_id
        if cid is None:
            raise ValueError("async_send_text 需要提供 chat_id 或设置默认 TELEGRAM_CHAT_ID")

        # 应用异步频率限制
        await self._async_rate_limit_check()

        await self.bot.send_message(chat_id=cid, text=text, parse_mode=parse_mode,
                                   disable_web_page_preview=disable_web_page_preview)

    def _send_with_retry(self, send_coro_func, max_retries: int = 2) -> any:
        """带简单重试机制的发送方法（RetryAfter会等待后重试一次）"""
        last_exception = None

        for attempt in range(max_retries + 1):
            try:
                # 执行发送 - send_coro_func 应该返回一个协程对象
                coro = send_coro_func()
                return self._run(coro)

            except RetryAfter as e:
                # RetryAfter: 更新全局限制时间
                self._handle_retry_after(e.retry_after)

                # 只重试一次
                if attempt == 0:
                    wait_time = e.retry_after + 2  # Telegram要求的等待时间 + 2秒缓冲
                    logging.warning(f'收到 Telegram RetryAfter 限制: {e.retry_after}秒，等待 {wait_time:.1f}秒后重试')
                    time.sleep(wait_time)
                    continue
                else:
                    # 第二次遇到RetryAfter，说明问题严重，直接抛出
                    logging.error(f'重试后仍然触发 RetryAfter: {e.retry_after}秒，放弃发送')
                    raise

            except TelegramError as e:
                last_exception = e
                error_msg = str(e).lower()

                # 只对明确的网络超时错误进行重试
                if 'timed out' in error_msg or 'timeout' in error_msg:
                    if attempt < max_retries:
                        wait_time = 1  # 固定等待1秒
                        logging.warning(f'网络超时，等待 {wait_time} 秒后重试 ({attempt + 1}/{max_retries}): {e}')
                        time.sleep(wait_time)
                        continue

                # 其他Telegram错误不重试
                logging.error(f'Telegram 错误（不重试）: {e}')
                raise

            except Exception as e:
                # 对于其他异常，不重试
                logging.error(f'发送消息时出现异常: {e}')
                raise

        # 如果所有重试都失败，抛出最后一个异常
        if last_exception:
            raise last_exception

    def send_text(
        self,
        text: str,
        chat_id: Optional[Union[int, str]] = None,
        parse_mode: Optional[str] = None,
        disable_web_page_preview: Optional[bool] = None,
    ) -> None:
        """同步发送文本消息（通过消息队列）。"""
        cid = chat_id or self.default_chat_id
        if cid is None:
            raise ValueError("send_text 需要提供 chat_id 或设置默认 TELEGRAM_CHAT_ID")

        # 创建发送函数（捕获闭包变量）
        def send_func():
            def create_send_coro():
                return self.bot.send_message(
                    chat_id=cid,
                    text=text,
                    parse_mode=parse_mode,
                    disable_web_page_preview=disable_web_page_preview
                )
            return self._send_with_retry(create_send_coro)

        # 通过队列发送
        return self._enqueue_send(send_func)

    def send_photo(
        self,
        photo: Union[str, bytes],
        caption: Optional[str] = None,
        chat_id: Optional[Union[int, str]] = None,
    ) -> None:
        """同步发送图片（通过消息队列）。photo 可为文件路径/URL 或字节流。"""
        cid = chat_id or self.default_chat_id
        if cid is None:
            raise ValueError("send_photo 需要提供 chat_id 或设置默认 TELEGRAM_CHAT_ID")

        def send_func():
            def create_send_coro():
                return self.bot.send_photo(chat_id=cid, photo=photo, caption=caption)
            return self._send_with_retry(create_send_coro)

        return self._enqueue_send(send_func)

    def send_document(
        self,
        document: Union[str, bytes],
        filename: Optional[str] = None,
        caption: Optional[str] = None,
        chat_id: Optional[Union[int, str]] = None,
    ) -> None:
        """同步发送文件（通过消息队列）。document 可为文件路径/URL 或字节流。"""
        cid = chat_id or self.default_chat_id
        if cid is None:
            raise ValueError("send_document 需要提供 chat_id 或设置默认 TELEGRAM_CHAT_ID")

        kwargs = {"chat_id": cid, "document": document}
        if filename:
            kwargs["filename"] = filename
        if caption:
            kwargs["caption"] = caption

        def send_func():
            def create_send_coro():
                return self.bot.send_document(**kwargs)
            return self._send_with_retry(create_send_coro)

        return self._enqueue_send(send_func)

    # ------------------------------ 注册处理器（接收消息） ------------------------------
    def register_command(
        self,
        command: str,
        callback: Callable[[Update, ContextTypes.DEFAULT_TYPE], None],
        chat_id: Optional[Union[int, str]] = None,
    ) -> None:
        """
        注册命令处理器，例如 /start。
        :param command: 不含斜杠的命令名
        :param callback: 函数签名为 (update, context)
        :param chat_id: 仅处理来自该 chat_id 的消息（可选）
        """
        async def _inner(update: Update, context: ContextTypes.DEFAULT_TYPE):
            if chat_id is not None:
                eff = update.effective_chat
                if not eff or eff.id != chat_id:
                    return
            await self._maybe_await(callback, update, context)

        self.application.add_handler(CommandHandler(command, _inner))

    def register_text_handler(
        self,
        callback: Callable[[Update, ContextTypes.DEFAULT_TYPE], None],
        chat_id: Optional[Union[int, str]] = None,
    ) -> None:
        """
        注册文本消息处理器（非命令）。
        :param callback: 函数签名为 (update, context)
        :param chat_id: 仅处理来自该 chat_id 的消息（可选）
        """
        async def _inner(update: Update, context: ContextTypes.DEFAULT_TYPE):
            if chat_id is not None:
                eff = update.effective_chat
                if not eff or eff.id != chat_id:
                    return
            await self._maybe_await(callback, update, context)

        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, _inner))

    # ------------------------------ 轮询控制 ------------------------------
    def start_polling(self, allowed_updates: Optional[Iterable[str]] = None) -> None:
        """在后台线程启动长轮询以接收消息。"""
        if self._poll_started:
            return
        self._poll_started = True

        def _run() -> None:
            # 在新线程中显式设置事件循环，避免 "There is no current event loop" 问题
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            try:
                logging.info('Telegram Bot 轮询线程启动')
                # 禁用信号处理器，避免在非主线程中使用信号处理的问题
                self.application.run_polling(
                    allowed_updates=allowed_updates,
                    drop_pending_updates=self.drop_pending_updates,
                    stop_signals=None,  # 禁用信号处理器
                )
            except Exception as e:
                if self._poll_started:  # 只有在应该运行时才记录错误
                    logging.error(f'Telegram Bot 轮询线程异常: {e}', exc_info=True)
                else:
                    logging.info('Telegram Bot 轮询线程正常退出')
            finally:
                logging.info('Telegram Bot 轮询线程已结束')

        self._poll_thread = threading.Thread(target=_run, name="tg-bot-polling", daemon=True)
        self._poll_thread.start()

    def stop(self, join_timeout: float = 5.0) -> None:
        """尝试停止轮询和消息队列工作线程。"""
        # 停止消息队列工作线程
        self._stop_queue_worker()

        if not self._poll_started:
            return

        self._poll_started = False

        try:
            # 尝试停止应用（在Linux环境中可能失效，因为没有信号处理器）
            if self.application.updater and self.application.updater.running:
                # 停止更新器
                self.application.updater.stop()
        except Exception as e:
            logging.debug(f'停止Telegram轮询时出现异常（可忽略）: {e}')

        # 等待轮询线程结束
        if self._poll_thread and self._poll_thread.is_alive():
            self._poll_thread.join(timeout=join_timeout)
            if self._poll_thread.is_alive():
                logging.warning(f'Telegram轮询线程在{join_timeout}秒后仍未结束')

        logging.info('Telegram Bot轮询已停止')

    # ------------------------------ 工具 ------------------------------
    @staticmethod
    async def _maybe_await(func: Callable, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """兼容同步/异步回调。"""
        result = func(update, context)
        if asyncio.iscoroutine(result):
            await result


__all__ = ["TelegramBot"]