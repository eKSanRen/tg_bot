# -*- coding: utf-8 -*-
"""
ZRedis: 轻量封装 redis-py，提供常用 Redis 操作，支持统一 key 前缀与 JSON 便捷方法。
环境变量支持：
- REDIS_URL
- REDIS_HOST (default: 127.0.0.1)
- REDIS_PORT (default: 6379)
- REDIS_DB   (default: 0)
- REDIS_PASSWORD
- REDIS_PREFIX (default: adsservice)
"""

import os
import json
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Union

import redis


class ZRedis:
    def __init__(
        self,
        url: Optional[str] = None,
        host: Optional[str] = None,
        port: Optional[int] = None,
        db: Optional[int] = None,
        password: Optional[str] = None,
        decode_responses: bool = True,
        prefix: Optional[str] = None,
    ) -> None:
        # 从环境获取默认配置
        url = url or os.getenv('REDIS_URL')
        host = host or os.getenv('REDIS_HOST', '127.0.0.1')
        port = int(port or os.getenv('REDIS_PORT', '6379'))
        db = int(db or os.getenv('REDIS_DB', '0'))
        password = password or os.getenv('REDIS_PASSWORD')
        prefix = prefix or os.getenv('REDIS_PREFIX', 'adsservice')

        if url:
            pool = redis.ConnectionPool.from_url(url, decode_responses=decode_responses)
        else:
            pool = redis.ConnectionPool(
                host=host, port=port, db=db, password=password, decode_responses=decode_responses
            )

        self._client = redis.Redis(connection_pool=pool)
        self._prefix = (prefix + ':') if prefix else ''

    # 基础工具
    def _k(self, key: str) -> str:
        return f"{self._prefix}{key}" if self._prefix else key

    @property
    def client(self) -> redis.Redis:
        return self._client

    # 通用
    def ping(self) -> bool:
        return bool(self._client.ping())

    def exists(self, key: str) -> bool:
        return bool(self._client.exists(self._k(key)))

    def delete(self, *keys: str) -> int:
        if not keys:
            return 0
        return int(self._client.delete(*[self._k(k) for k in keys]))

    def expire(self, key: str, seconds: int) -> bool:
        return bool(self._client.expire(self._k(key), seconds))

    def ttl(self, key: str) -> int:
        return int(self._client.ttl(self._k(key)))

    # 字符串
    def get(self, key: str) -> Optional[str]:
        return self._client.get(self._k(key))

    def set(
        self, key: str, value: Union[str, bytes, int, float], ex: Optional[int] = None, px: Optional[int] = None,
        nx: Optional[bool] = None, xx: Optional[bool] = None
    ) -> bool:
        return bool(self._client.set(self._k(key), value, ex=ex, px=px, nx=nx, xx=xx))

    def setex(self, key: str, seconds: int, value: Union[str, bytes, int, float]) -> bool:
        return bool(self._client.setex(self._k(key), seconds, value))

    def mget(self, keys: Sequence[str]) -> List[Optional[str]]:
        return list(self._client.mget([self._k(k) for k in keys]))

    def mset(self, mapping: Mapping[str, Union[str, bytes, int, float]]) -> bool:
        return bool(self._client.mset({self._k(k): v for k, v in mapping.items()}))

    def incr(self, key: str, amount: int = 1) -> int:
        return int(self._client.incr(self._k(key), amount))

    def decr(self, key: str, amount: int = 1) -> int:
        return int(self._client.decr(self._k(key), amount))

    # Hash
    def hset(self, name: str, key: str, value: Union[str, bytes, int, float]) -> int:
        return int(self._client.hset(self._k(name), key, value))

    def hmset(self, name: str, mapping: Mapping[str, Union[str, bytes, int, float]]) -> bool:
        # redis-py 4+ 推荐使用 hset(name, mapping=mapping)
        return bool(self._client.hset(self._k(name), mapping=mapping))

    def hget(self, name: str, key: str) -> Optional[str]:
        return self._client.hget(self._k(name), key)

    def hmget(self, name: str, keys: Sequence[str]) -> List[Optional[str]]:
        return list(self._client.hmget(self._k(name), keys))

    def hgetall(self, name: str) -> Dict[str, str]:
        return {k: v for k, v in self._client.hgetall(self._k(name)).items()}

    # Set
    def sadd(self, name: str, *values: Union[str, bytes, int, float]) -> int:
        return int(self._client.sadd(self._k(name), *values))

    def srem(self, name: str, *values: Union[str, bytes, int, float]) -> int:
        return int(self._client.srem(self._k(name), *values))

    def smembers(self, name: str) -> set:
        return set(self._client.smembers(self._k(name)))

    def sismember(self, name: str, value: Union[str, bytes, int, float]) -> bool:
        return bool(self._client.sismember(self._k(name), value))

    # List
    def lpush(self, name: str, *values: Union[str, bytes, int, float]) -> int:
        return int(self._client.lpush(self._k(name), *values))

    def rpush(self, name: str, *values: Union[str, bytes, int, float]) -> int:
        return int(self._client.rpush(self._k(name), *values))

    def lpop(self, name: str) -> Optional[str]:
        return self._client.lpop(self._k(name))

    def rpop(self, name: str) -> Optional[str]:
        return self._client.rpop(self._k(name))

    def blpop(self, keys: Union[str, Sequence[str]], timeout: int = 0):
        keys_seq = [keys] if isinstance(keys, str) else list(keys)
        keys_seq = [self._k(k) for k in keys_seq]
        return self._client.blpop(keys_seq, timeout=timeout)

    def brpop(self, keys: Union[str, Sequence[str]], timeout: int = 0):
        keys_seq = [keys] if isinstance(keys, str) else list(keys)
        keys_seq = [self._k(k) for k in keys_seq]
        return self._client.brpop(keys_seq, timeout=timeout)

    def lrange(self, name: str, start: int, end: int) -> List[str]:
        return list(self._client.lrange(self._k(name), start, end))

    def llen(self, name: str) -> int:
        return int(self._client.llen(self._k(name)))

    # Pub/Sub（简单封装）
    def publish(self, channel: str, message: str) -> int:
        return int(self._client.publish(self._k(channel), message))

    def pubsub(self):
        ps = self._client.pubsub()
        # 注意：频道也会加前缀
        original_subscribe = ps.subscribe
        def _subscribe(*channels, **kwargs):
            # 处理位置参数
            prefixed_channels = [self._k(c) for c in channels]
            # 处理关键字参数（频道名作为键）
            prefixed_kwargs = {self._k(k): v for k, v in kwargs.items()}
            return original_subscribe(*prefixed_channels, **prefixed_kwargs)
        ps.subscribe = _subscribe  # type: ignore
        return ps

    # JSON 便捷方法
    def set_json(self, key: str, obj: Any, ex: Optional[int] = None) -> bool:
        return self.set(key, json.dumps(obj, ensure_ascii=False), ex=ex)

    def get_json(self, key: str, default: Any = None) -> Any:
        v = self.get(key)
        if v is None:
            return default
        try:
            return json.loads(v)
        except Exception:
            return default

    # 分布式锁
    def lock(self, name: str, timeout: Optional[int] = None, blocking_timeout: Optional[int] = None):
        return self._client.lock(self._k(name), timeout=timeout, blocking_timeout=blocking_timeout)


__all__ = ['ZRedis']