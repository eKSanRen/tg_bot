# -*- coding: utf-8 -*-
"""
Redis订阅监听封装
提供Redis发布/订阅模式的简化接口，支持多线程订阅监听
"""

import os
import json
import logging
import threading
from typing import Any, Callable, Dict, Optional
from .zredis import ZRedis


class RedisSubscriber:
    """Redis订阅监听器"""
    
    def __init__(self, redis_client: Optional[ZRedis] = None, **redis_config):
        """
        初始化Redis订阅器
        
        Args:
            redis_client: 现有的ZRedis客户端实例，如果提供则直接使用
            **redis_config: ZRedis构造参数，当redis_client为None时使用
        """
        if redis_client is not None:
            self.redis = redis_client
        else:
            self.redis = ZRedis(**redis_config)
        
        # 线程控制
        self._subscriber_threads: Dict[str, threading.Thread] = {}
        self._stop_events: Dict[str, threading.Event] = {}
        self._pubsubs: Dict[str, Any] = {}
    
    def subscribe(self, channel: str, message_handler: Callable[[Dict], None], 
                  thread_name: Optional[str] = None) -> str:
        """
        订阅指定频道
        
        Args:
            channel: 订阅的频道名
            message_handler: 消息处理回调函数，接收解析后的消息字典
            thread_name: 线程名称，如果不指定则使用channel名称
            
        Returns:
            subscription_id: 订阅ID，用于停止订阅
        """
        subscription_id = thread_name or f"subscriber_{channel}"
        
        # 如果已有同名订阅，先停止
        if subscription_id in self._subscriber_threads:
            self.unsubscribe(subscription_id)
        
        # 创建停止事件
        stop_event = threading.Event()
        self._stop_events[subscription_id] = stop_event
        
        # 启动订阅线程
        thread = threading.Thread(
            target=self._run_subscriber,
            args=(channel, message_handler, stop_event, subscription_id),
            name=subscription_id,
            daemon=True
        )
        self._subscriber_threads[subscription_id] = thread
        thread.start()
        
        logging.info(f'Redis订阅线程已启动', extra={
            'subscription_id': subscription_id,
            'channel': channel,
            'thread_name': thread.name
        })
        
        return subscription_id
    
    def unsubscribe(self, subscription_id: str):
        """
        停止指定的订阅
        
        Args:
            subscription_id: 订阅ID
        """
        if subscription_id not in self._subscriber_threads:
            return
        
        # 设置停止标志
        if subscription_id in self._stop_events:
            self._stop_events[subscription_id].set()
        
        # 关闭pubsub连接
        if subscription_id in self._pubsubs:
            try:
                self._pubsubs[subscription_id].close()
            except Exception:
                pass
            del self._pubsubs[subscription_id]
        
        # 等待线程结束
        thread = self._subscriber_threads[subscription_id]
        thread.join(timeout=2)
        
        # 清理资源
        del self._subscriber_threads[subscription_id]
        if subscription_id in self._stop_events:
            del self._stop_events[subscription_id]
        
        logging.info(f'Redis订阅线程已停止', extra={'subscription_id': subscription_id})
    
    def unsubscribe_all(self):
        """停止所有订阅"""
        subscription_ids = list(self._subscriber_threads.keys())
        for subscription_id in subscription_ids:
            self.unsubscribe(subscription_id)
    
    def _run_subscriber(self, channel: str, message_handler: Callable[[Dict], None],
                       stop_event: threading.Event, subscription_id: str):
        """
        订阅线程的运行函数

        Args:
            channel: 订阅频道
            message_handler: 消息处理函数
            stop_event: 停止事件
            subscription_id: 订阅ID
        """
        pubsub = None
        retry_count = 0
        max_retries = 5
        base_retry_delay = 1.0  # 基础重试延迟（秒）

        while not stop_event.is_set() and retry_count <= max_retries:
            try:
                # 创建pubsub连接
                pubsub = self.redis.pubsub()
                self._pubsubs[subscription_id] = pubsub
                pubsub.subscribe(channel)

                logging.info(f'已订阅Redis频道', extra={
                    'subscription_id': subscription_id,
                    'channel': channel,
                    'retry_count': retry_count
                })

                # 重置重试计数器（连接成功）
                retry_count = 0

                # 监听消息
                for message in pubsub.listen():
                    if stop_event.is_set():
                        break

                    if not isinstance(message, dict):
                        continue

                    if message.get('type') != 'message':
                        continue

                    # 解析消息数据
                    data = message.get('data')
                    try:
                        parsed_data = self._parse_message_data(data)
                        if parsed_data is None:
                            continue

                        # 调用消息处理函数
                        message_handler(parsed_data)

                    except Exception as e:
                        logging.error(f'消息处理异常', extra={
                            'subscription_id': subscription_id,
                            'channel': channel,
                            'error': str(e),
                            'raw_data': str(data)
                        }, exc_info=True)

            except Exception as e:
                retry_count += 1

                if retry_count > max_retries:
                    logging.error(f'订阅线程重试次数超限，停止重连', extra={
                        'subscription_id': subscription_id,
                        'channel': channel,
                        'error': str(e),
                        'max_retries': max_retries
                    }, exc_info=True)
                    break

                # 计算重试延迟（指数退避）
                retry_delay = base_retry_delay * (2 ** (retry_count - 1))
                retry_delay = min(retry_delay, 60.0)  # 最大延迟60秒

                logging.warning(f'订阅线程异常，将在{retry_delay:.1f}秒后重试', extra={
                    'subscription_id': subscription_id,
                    'channel': channel,
                    'error': str(e),
                    'retry_count': retry_count,
                    'retry_delay': retry_delay
                })

                # 清理当前连接
                if pubsub is not None:
                    try:
                        pubsub.close()
                    except Exception:
                        pass
                    pubsub = None

                # 等待重试延迟
                if not stop_event.wait(retry_delay):
                    # stop_event未被设置，继续重试
                    continue
                else:
                    # stop_event被设置，退出循环
                    break

        # 清理资源
        if pubsub is not None:
            try:
                pubsub.close()
            except Exception:
                pass
        if subscription_id in self._pubsubs:
            del self._pubsubs[subscription_id]

        logging.info(f'订阅线程已退出', extra={
            'subscription_id': subscription_id,
            'channel': channel
        })
    
    def _parse_message_data(self, data: Any) -> Optional[Dict]:
        """
        解析消息数据
        
        Args:
            data: 原始消息数据
            
        Returns:
            解析后的字典数据，解析失败返回None
        """
        try:
            # 处理bytes类型数据
            if isinstance(data, (bytes, bytearray)):
                data = data.decode('utf-8', errors='ignore')
            
            # 解析JSON字符串
            if isinstance(data, str):
                return json.loads(data)
            
            # 如果已经是字典，直接返回
            if isinstance(data, dict):
                return data
            
            return None
            
        except Exception as e:
            logging.error(f'消息数据解析失败', extra={
                'raw_data': str(data),
                'error': str(e)
            })
            return None
    
    def publish(self, channel: str, message: Dict[str, Any]) -> int:
        """
        发布消息到指定频道
        
        Args:
            channel: 发布频道
            message: 要发布的消息字典
            
        Returns:
            接收到消息的订阅者数量
        """
        message_str = json.dumps(message, ensure_ascii=False)
        return self.redis.publish(channel, message_str)
    
    def is_subscribed(self, subscription_id: str) -> bool:
        """
        检查指定订阅是否在运行
        
        Args:
            subscription_id: 订阅ID
            
        Returns:
            是否在运行
        """
        thread = self._subscriber_threads.get(subscription_id)
        return thread is not None and thread.is_alive()
    
    def get_active_subscriptions(self) -> Dict[str, str]:
        """
        获取所有活跃的订阅信息
        
        Returns:
            订阅ID到线程名的映射
        """
        return {
            sub_id: thread.name 
            for sub_id, thread in self._subscriber_threads.items()
            if thread.is_alive()
        }


__all__ = ['RedisSubscriber']