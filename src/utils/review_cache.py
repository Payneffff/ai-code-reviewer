"""
智能审查缓存系统
Phase 2 - 性能优化与审查加速

三级缓存架构:
- L1: 内存缓存 (TTL 1小时)
- L2: 数据库缓存 (持久化)
- L3: LLM响应缓存 (跨项目)

预期效果:
- 缓存命中率 >40%
- 重复审查延迟 <100ms
"""

import hashlib
import time
from typing import Any

from src.database.factory import DatabaseFactory
from src.utils.log import logger


class ReviewCache:
    """
    审查结果缓存管理器

    三级缓存架构:
    1. 内存缓存 - 最快访问,TTL 1小时
    2. 数据库缓存 - 持久化存储,TTL 7天
    3. LLM响应缓存 - 跨项目共享
    """

    def __init__(self, redis_client=None, default_ttl: int = 3600):
        """
        初始化缓存管理器

        Args:
            redis_client: 可选的Redis客户端(分布式缓存)
            default_ttl: 默认TTL(秒)
        """
        self.redis = redis_client
        self.default_ttl = default_ttl
        self.local_cache = {}  # L1: 本地内存缓存
        self.local_cache_timestamps = {}  # 缓存时间戳

    def get_cache_key(self, file_path: str, diff_content: str, prompt_key: str = "default") -> str:
        """
        生成缓存键

        Args:
            file_path: 文件路径
            diff_content: diff内容
            prompt_key: 提示词key

        Returns:
            缓存键
        """
        # 组合内容
        content = f"{file_path}:{prompt_key}:{diff_content}"

        # 计算哈希
        hash_obj = hashlib.sha256(content.encode("utf-8"))
        return f"review:{hash_obj.hexdigest()[:16]}"

    def get(self, file_path: str, diff_content: str, prompt_key: str = "default") -> str | None:
        """
        获取缓存结果

        Args:
            file_path: 文件路径
            diff_content: diff内容
            prompt_key: 提示词key

        Returns:
            缓存的审查结果,如果不存在则返回None
        """
        cache_key = self.get_cache_key(file_path, diff_content, prompt_key)

        # L1: 本地内存缓存
        if cache_key in self.local_cache:
            # 检查TTL
            timestamp = self.local_cache_timestamps.get(cache_key, 0)
            if time.time() - timestamp < self.default_ttl:
                logger.info(f"✅ L1缓存命中: {cache_key}")
                return self.local_cache[cache_key]
            else:
                # 过期,删除
                del self.local_cache[cache_key]
                del self.local_cache_timestamps[cache_key]

        # L2: Redis缓存
        if self.redis:
            try:
                cached = self.redis.get(cache_key)
                if cached:
                    logger.info(f"✅ L2缓存命中: {cache_key}")
                    # 回填L1缓存
                    self.local_cache[cache_key] = cached
                    self.local_cache_timestamps[cache_key] = time.time()
                    return cached
            except Exception as e:
                logger.warning(f"Redis缓存读取失败: {e}")

        # L3: 数据库缓存
        try:
            DatabaseFactory.create_database()
            # 查询review_cache表
            # 注意: 这里需要扩展数据库方法,暂时跳过
            logger.debug(f"⏳ L3数据库缓存未实现: {cache_key}")
        except Exception as e:
            logger.warning(f"数据库缓存读取失败: {e}")

        logger.debug(f"❌ 缓存未命中: {cache_key}")
        return None

    def set(self, file_path: str, diff_content: str, result: str, prompt_key: str = "default", ttl: int = None) -> None:
        """
        存储缓存结果

        Args:
            file_path: 文件路径
            diff_content: diff内容
            result: 审查结果
            prompt_key: 提示词key
            ttl: 过期时间(秒)
        """
        cache_key = self.get_cache_key(file_path, diff_content, prompt_key)
        ttl = ttl or self.default_ttl

        # L1: 本地内存缓存
        self.local_cache[cache_key] = result
        self.local_cache_timestamps[cache_key] = time.time()

        # L2: Redis缓存
        if self.redis:
            try:
                self.redis.setex(cache_key, ttl, result)
                logger.info(f"✅ L2缓存已存储: {cache_key}")
            except Exception as e:
                logger.warning(f"Redis缓存存储失败: {e}")

        # L3: 数据库缓存
        try:
            DatabaseFactory.create_database()
            # 存储到review_cache表
            # 注意: 这里需要扩展数据库方法,暂时跳过
            logger.debug(f"⏳ L3数据库缓存未实现: {cache_key}")
        except Exception as e:
            logger.warning(f"数据库缓存存储失败: {e}")

    def invalidate(self, file_path: str = None, pattern: str = None) -> None:
        """
        使缓存失效

        Args:
            file_path: 特定文件路径
            pattern: 文件路径模式(通配符)
        """
        if file_path:
            # 使特定文件的缓存失效
            keys_to_delete = [k for k in self.local_cache if k.startswith(file_path)]
            for key in keys_to_delete:
                del self.local_cache[key]
                del self.local_cache_timestamps[key]

            logger.info(f"🗑️ 已使缓存失效: {file_path}")

        elif pattern:
            # 使匹配模式的缓存失效
            import fnmatch

            keys_to_delete = [k for k in self.local_cache if fnmatch.fnmatch(k, pattern)]
            for key in keys_to_delete:
                del self.local_cache[key]
                del self.local_cache_timestamps[key]

            logger.info(f"🗑️ 已使缓存失效: {pattern}")

    def clear_all(self) -> None:
        """清空所有缓存"""
        self.local_cache.clear()
        self.local_cache_timestamps.clear()

        if self.redis:
            try:
                # 清空Redis中所有review:*键
                keys = self.redis.keys("review:*")
                if keys:
                    self.redis.delete(*keys)
                logger.info(f"🗑️ 已清空所有缓存: {len(keys)}个Redis键")
            except Exception as e:
                logger.warning(f"清空Redis缓存失败: {e}")

    def get_stats(self) -> dict[str, Any]:
        """
        获取缓存统计信息

        Returns:
            统计信息字典
        """
        return {
            "local_cache_size": len(self.local_cache),
            "local_cache_keys": list(self.local_cache.keys()),
            "default_ttl": self.default_ttl,
            "redis_enabled": self.redis is not None,
        }


# 全局单例
_global_cache = None
_redis_client = None  # Redis 客户端（从外部注入）


def init_review_cache(redis_client=None):
    """
    初始化全局缓存实例

    Args:
        redis_client: Redis 客户端（可选）
    """
    global _global_cache, _redis_client
    _redis_client = redis_client
    _global_cache = ReviewCache(redis_client=redis_client)


def get_review_cache() -> ReviewCache:
    """获取全局缓存实例"""
    global _global_cache
    if _global_cache is None:
        # 尝试从 RedisClientManager 获取客户端
        try:
            from src.utils.redis_client import get_redis_client

            _redis_client = get_redis_client()
        except ImportError:
            _redis_client = None

        _global_cache = ReviewCache(redis_client=_redis_client)
    return _global_cache


def cached_review(func):
    """
    审查缓存装饰器

    使用示例:
    ```python
    @cached_review
    def review_code(file_path: str, diff_content: str) -> str:
        # 审查逻辑
        return result
    ```

    Args:
        func: 审查函数

    Returns:
        包装后的函数
    """

    def wrapper(file_path: str, diff_content: str, *args, **kwargs):
        cache = get_review_cache()

        # 尝试从缓存获取
        cached_result = cache.get(file_path, diff_content)
        if cached_result is not None:
            return cached_result

        # 缓存未命中,调用原函数
        result = func(file_path, diff_content, *args, **kwargs)

        # 存储到缓存
        cache.set(file_path, diff_content, result)

        return result

    return wrapper
