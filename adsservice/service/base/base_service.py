from tools.zthread import *
from tools.zredis import ZRedis, RedisSubscriber
import os
import logging
from db.conf import Redis as RedisConf

class BaseService:
    """
    业务处理基类
    """
    def __init__(self, *args, **kwargs):
        self.loop = Async_loop()
        self.opt_list = []
        # 初始化 Redis 客户端，供子类直接使用
        # 兼容优先级：环境变量 > 项目配置(db.conf.Redis) > 内置默认(52.221.236.6:6380)
        conf_host = getattr(RedisConf, 'HOST', '52.221.236.6')
        conf_port = getattr(RedisConf, 'PORT', 6380)
        conf_db = getattr(RedisConf, 'DB', 0)
        conf_password = getattr(RedisConf, 'PASSWORD', None)

        # 解析最终配置（用于日志观测）
        resolved = {
            'host': os.getenv('REDIS_HOST', conf_host),
            'port': int(os.getenv('REDIS_PORT', conf_port)),
            'db': int(os.getenv('REDIS_DB', conf_db)),
            'password_set': bool(os.getenv('REDIS_PASSWORD', conf_password)),
            'prefix': os.getenv('REDIS_PREFIX', 'adsservice'),
            'env': os.getenv('w_env')
        }

        self.redis = ZRedis(
            url=os.getenv('REDIS_URL'),
            host=resolved['host'],
            port=resolved['port'],
            db=resolved['db'],
            password=os.getenv('REDIS_PASSWORD', conf_password),
            prefix=resolved['prefix']
        )
        # 初始化 Redis 订阅器，使用相同的redis客户端
        self.redis_subscriber = RedisSubscriber(redis_client=self.redis)

        # 打印初始化信息（不包含敏感值）
        try:
            logging.info('Redis 客户端已初始化', extra={
                'host': resolved['host'],
                'port': resolved['port'],
                'db': resolved['db'],
                'prefix': resolved['prefix'],
                'env': resolved['env']
            })
        except Exception:
            pass

    async def handle(self, *args, **kwargs):
        """
        实际耗时业务
        :param args:
        :param kwargs:
        :return:
        """
        pass

    def go(self, *args, **kwargs):
        """
        接口调用
        :return:
        """
        pass

    def add_opt(self, opt: str):
        """
        添加一个操作到操作列表
        :param opt: Command 实例
        """
        self.opt_list.append(opt)
    
    # Redis订阅相关方法
    def subscribe_channel(self, channel: str, message_handler, thread_name=None):
        """
        订阅Redis频道
        :param channel: 频道名称
        :param message_handler: 消息处理函数
        :param thread_name: 线程名称（可选）
        :return: 订阅ID
        """
        return self.redis_subscriber.subscribe(channel, message_handler, thread_name)
    
    def unsubscribe_channel(self, subscription_id: str):
        """
        取消订阅
        :param subscription_id: 订阅ID
        """
        self.redis_subscriber.unsubscribe(subscription_id)
    
    def publish_message(self, channel: str, message: dict):
        """
        发布消息到Redis频道
        :param channel: 频道名称
        :param message: 消息字典
        :return: 接收消息的订阅者数量
        """
        return self.redis_subscriber.publish(channel, message)
    
    def get_active_subscriptions(self):
        """
        获取当前活跃的订阅
        :return: 订阅信息字典
        """
        return self.redis_subscriber.get_active_subscriptions()
    
    def cleanup(self):
        """
        清理资源，包括停止所有订阅
        """
        self.redis_subscriber.unsubscribe_all()