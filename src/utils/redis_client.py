"""
Redis 客户端初始化模块

提供 Redis 客户端的单例管理和初始化功能
"""

import os
from typing import Optional

import redis
from redis import Redis

from src.utils.log import logger


class RedisClientManager:
    """Redis 客户端管理器（单例模式）"""

    _instance: Optional[Redis] = None
    _enabled: bool = False

    @classmethod
    def is_enabled(cls) -> bool:
        """检查 Redis 是否启用"""
        return cls._enabled

    @classmethod
    def get_client(cls) -> Optional[Redis]:
        """获取 Redis 客户端实例"""
        return cls._instance

    @classmethod
    def initialize(cls) -> Optional[Redis]:
        """
        初始化 Redis 客户端

        根据环境变量配置创建 Redis 连接：
        - REDIS_ENABLED=1 时启用
        - 连接失败会记录警告但不抛出异常（降级为无缓存模式）

        Returns:
            Redis 客户端实例，如果未启用或连接失败则返回 None
        """
        # 检查是否启用
        enabled = os.environ.get("REDIS_ENABLED", "0") == "1"
        if not enabled:
            logger.info("Redis 缓存未启用（REDIS_ENABLED=0）")
            cls._enabled = False
            return None

        try:
            # 读取配置（支持带 CACHE 后缀的配置项，回退到通用配置）
            host = os.environ.get("REDIS_CACHE_HOST") or os.environ.get("REDIS_HOST", "localhost")
            port = int(os.environ.get("REDIS_CACHE_PORT") or os.environ.get("REDIS_PORT", "6379"))
            password = os.environ.get("REDIS_CACHE_PASSWORD") or os.environ.get("REDIS_PASSWORD", "")
            db = int(os.environ.get("REDIS_CACHE_DB") or os.environ.get("REDIS_DB", "0"))
            timeout = int(os.environ.get("REDIS_CACHE_TIMEOUT") or os.environ.get("REDIS_TIMEOUT", "5"))
            key_prefix = os.environ.get("REDIS_KEY_PREFIX", "ai_review:")

            # 创建连接池
            pool = redis.ConnectionPool(
                host=host,
                port=port,
                password=password if password else None,
                db=db,
                socket_timeout=timeout,
                socket_connect_timeout=timeout,
                decode_responses=True,  # 自动解码为字符串
            )

            # 创建客户端
            client = Redis(connection_pool=pool)

            # 测试连接
            client.ping()

            cls._instance = client
            cls._enabled = True

            logger.info(f"✅ Redis 缓存已启用: {host}:{port}/{db}")
            return client

        except redis.ConnectionError as e:
            logger.warning(f"⚠️ Redis 连接失败，将降级为内存缓存: {e}")
            cls._enabled = False
            return None
        except Exception as e:
            logger.warning(f"⚠️ Redis 初始化失败，将降级为内存缓存: {e}")
            cls._enabled = False
            return None

    @classmethod
    def close(cls):
        """关闭 Redis 连接"""
        if cls._instance:
            try:
                cls._instance.close()
                logger.info("Redis 连接已关闭")
            except Exception as e:
                logger.warning(f"关闭 Redis 连接失败: {e}")
            finally:
                cls._instance = None
                cls._enabled = False


def get_redis_client() -> Optional[Redis]:
    """
    获取 Redis 客户端（便捷函数）

    Returns:
        Redis 客户端实例，如果未启用则返回 None
    """
    return RedisClientManager.get_client()


def is_redis_enabled() -> bool:
    """
    检查 Redis 是否启用（便捷函数）

    Returns:
        True 如果 Redis 已启用且连接正常
    """
    return RedisClientManager.is_enabled()
