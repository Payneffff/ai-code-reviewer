"""
ReviewCache 审查缓存系统测试
测试三级缓存架构：内存缓存、Redis缓存、数据库缓存
"""

import time
from unittest.mock import Mock, MagicMock, patch
from src.utils.review_cache import ReviewCache, get_review_cache, cached_review


class TestReviewCache:
    """ReviewCache 测试"""

    def test_cache_init(self):
        """测试缓存初始化"""
        cache = ReviewCache()

        assert cache.redis is None
        assert cache.default_ttl == 3600
        assert cache.local_cache == {}
        assert cache.local_cache_timestamps == {}

    def test_cache_init_with_custom_ttl(self):
        """测试自定义 TTL 初始化"""
        cache = ReviewCache(default_ttl=7200)

        assert cache.default_ttl == 7200

    def test_cache_init_with_redis(self):
        """测试带 Redis 客户端的初始化"""
        mock_redis = Mock()

        cache = ReviewCache(redis_client=mock_redis, default_ttl=1800)

        assert cache.redis == mock_redis
        assert cache.default_ttl == 1800

    def test_get_cache_key(self):
        """测试缓存键生成"""
        cache = ReviewCache()

        key1 = cache.get_cache_key("test.py", "diff content", "python")
        key2 = cache.get_cache_key("test.py", "diff content", "python")
        key3 = cache.get_cache_key("test.py", "different diff", "python")

        # 相同输入应该生成相同的键
        assert key1 == key2

        # 不同输入应该生成不同的键
        assert key1 != key3

        # 键应该以 "review:" 开头
        assert key1.startswith("review:")

        # 键长度应该是固定的（SHA256 哈希前16位）
        assert len(key1) == len("review:") + 16

    def test_get_cache_key_consistency(self):
        """测试缓存键一致性"""
        cache = ReviewCache()

        # 多次调用应该生成相同的键
        key = cache.get_cache_key("file.py", "content", "prompt")
        for _ in range(10):
            assert cache.get_cache_key("file.py", "content", "prompt") == key

    def test_set_and_get_local_cache(self):
        """测试本地缓存设置和获取"""
        cache = ReviewCache()

        # 设置缓存
        cache.set("test.py", "diff content", "review result", "python")

        # 获取缓存
        result = cache.get("test.py", "diff content", "python")

        assert result == "review result"

    def test_get_cache_miss(self):
        """测试缓存未命中"""
        cache = ReviewCache()

        result = cache.get("test.py", "diff content", "python")

        assert result is None

    def test_cache_ttl_expiration(self):
        """测试 TTL 过期"""
        cache = ReviewCache(default_ttl=1)  # 1秒 TTL

        # 设置缓存
        cache.set("test.py", "diff content", "review result", "python")

        # 立即获取应该命中
        result = cache.get("test.py", "diff content", "python")
        assert result == "review result"

        # 等待过期
        time.sleep(1.5)

        # 过期后应该未命中
        result = cache.get("test.py", "diff content", "python")
        assert result is None

    def test_cache_with_custom_ttl(self):
        """测试自定义 TTL"""
        cache = ReviewCache(default_ttl=10)

        # 设置短 TTL
        cache.set("test.py", "diff content", "review result", "python", ttl=1)

        # 立即获取应该命中
        result = cache.get("test.py", "diff content", "python")
        assert result == "review result"

        # 等待过期
        time.sleep(1.5)

        # 应该过期
        result = cache.get("test.py", "diff content", "python")
        assert result is None

    def test_redis_cache_set(self):
        """测试 Redis 缓存设置"""
        mock_redis = Mock()

        cache = ReviewCache(redis_client=mock_redis)

        cache.set("test.py", "diff content", "review result", "python")

        # 验证 Redis 被调用
        mock_redis.setex.assert_called_once()

    def test_redis_cache_get_hit(self):
        """测试 Redis 缓存命中"""
        mock_redis = Mock()
        mock_redis.get.return_value = b"cached result"

        cache = ReviewCache(redis_client=mock_redis)

        result = cache.get("test.py", "diff content", "python")

        assert result == "cached result"
        mock_redis.get.assert_called_once()

        # 验证回填到本地缓存
        cache_key = cache.get_cache_key("test.py", "diff content", "python")
        assert cache_key in cache.local_cache

    def test_redis_cache_get_miss(self):
        """测试 Redis 缓存未命中"""
        mock_redis = Mock()
        mock_redis.get.return_value = None

        cache = ReviewCache(redis_client=mock_redis)

        result = cache.get("test.py", "diff content", "python")

        assert result is None
        mock_redis.get.assert_called_once()

    def test_redis_cache_error_handling(self):
        """测试 Redis 错误处理"""
        mock_redis = Mock()
        mock_redis.get.side_effect = Exception("Redis error")

        cache = ReviewCache(redis_client=mock_redis)

        # Redis 错误不应该影响本地缓存
        cache.set("test.py", "diff content", "review result", "python")
        result = cache.get("test.py", "diff content", "python")

        assert result == "review result"

    def test_invalidate_by_file_path(self):
        """测试按文件路径使缓存失效"""
        cache = ReviewCache()

        # 设置多个缓存
        cache.set("test.py", "diff1", "result1", "python")
        cache.set("test.py", "diff2", "result2", "python")
        cache.set("other.py", "diff1", "result3", "python")

        # 使 test.py 的缓存失效
        cache.invalidate(file_path="test.py")

        # test.py 的缓存应该失效
        result1 = cache.get("test.py", "diff1", "python")
        result2 = cache.get("test.py", "diff2", "python")
        assert result1 is None
        assert result2 is None

        # other.py 的缓存应该保留
        result3 = cache.get("other.py", "diff1", "python")
        assert result3 == "result3"

    def test_invalidate_by_pattern(self):
        """测试按模式使缓存失效"""
        cache = ReviewCache()

        # 设置多个缓存
        cache.set("test.py", "diff1", "result1", "python")
        cache.set("test.js", "diff1", "result2", "javascript")
        cache.set("other.py", "diff1", "result3", "python")

        # 使所有 .py 文件的缓存失效
        cache.invalidate(pattern="*py")

        # test.py 和 other.py 的缓存应该失效
        result1 = cache.get("test.py", "diff1", "python")
        result3 = cache.get("other.py", "diff1", "python")
        assert result1 is None
        assert result3 is None

        # test.js 的缓存应该保留
        result2 = cache.get("test.js", "diff1", "javascript")
        assert result2 == "result2"

    def test_clear_all(self):
        """测试清空所有缓存"""
        mock_redis = Mock()
        mock_redis.keys.return_value = ["review:key1", "review:key2"]

        cache = ReviewCache(redis_client=mock_redis)

        # 设置缓存
        cache.set("test1.py", "diff1", "result1", "python")
        cache.set("test2.py", "diff2", "result2", "python")

        # 清空所有缓存
        cache.clear_all()

        # 本地缓存应该清空
        assert len(cache.local_cache) == 0
        assert len(cache.local_cache_timestamps) == 0

        # Redis 缓存应该清空
        mock_redis.keys.assert_called_once_with("review:*")
        mock_redis.delete.assert_called_once_with("review:key1", "review:key2")

    def test_clear_all_no_redis(self):
        """测试清空所有缓存（无 Redis）"""
        cache = ReviewCache()

        # 设置缓存
        cache.set("test.py", "diff", "result", "python")

        # 清空所有缓存
        cache.clear_all()

        # 本地缓存应该清空
        assert len(cache.local_cache) == 0

    def test_clear_all_redis_error(self):
        """测试清空所有缓存（Redis 错误）"""
        mock_redis = Mock()
        mock_redis.keys.side_effect = Exception("Redis error")

        cache = ReviewCache(redis_client=mock_redis)

        # 设置缓存
        cache.set("test.py", "diff", "result", "python")

        # 清空所有缓存（不应该抛出异常）
        cache.clear_all()

        # 本地缓存应该清空
        assert len(cache.local_cache) == 0

    def test_get_stats(self):
        """测试获取缓存统计"""
        cache = ReviewCache()

        # 初始状态
        stats = cache.get_stats()
        assert stats["local_cache_size"] == 0
        assert stats["local_cache_keys"] == []
        assert stats["default_ttl"] == 3600
        assert stats["redis_enabled"] is False

        # 添加缓存后
        cache.set("test.py", "diff", "result", "python")
        cache.set("other.py", "diff", "result", "python")

        stats = cache.get_stats()
        assert stats["local_cache_size"] == 2
        assert len(stats["local_cache_keys"]) == 2
        assert stats["redis_enabled"] is False

    def test_get_stats_with_redis(self):
        """测试获取缓存统计（带 Redis）"""
        mock_redis = Mock()
        cache = ReviewCache(redis_client=mock_redis)

        stats = cache.get_stats()
        assert stats["redis_enabled"] is True

    def test_multiple_cache_entries(self):
        """测试多个缓存条目"""
        cache = ReviewCache()

        # 设置多个缓存
        cache.set("file1.py", "diff1", "result1", "python")
        cache.set("file2.py", "diff2", "result2", "javascript")
        cache.set("file3.py", "diff3", "result3", "python")

        # 验证每个缓存
        assert cache.get("file1.py", "diff1", "python") == "result1"
        assert cache.get("file2.py", "diff2", "javascript") == "result2"
        assert cache.get("file3.py", "diff3", "python") == "result3"

        # 验证缓存统计
        stats = cache.get_stats()
        assert stats["local_cache_size"] == 3

    def test_cache_overwrite(self):
        """测试缓存覆盖"""
        cache = ReviewCache()

        # 设置缓存
        cache.set("test.py", "diff", "result1", "python")
        result = cache.get("test.py", "diff", "python")
        assert result == "result1"

        # 覆盖缓存
        cache.set("test.py", "diff", "result2", "python")
        result = cache.get("test.py", "diff", "python")
        assert result == "result2"

        # 缓存大小应该仍然是 1
        stats = cache.get_stats()
        assert stats["local_cache_size"] == 1


class TestGlobalCache:
    """全局缓存实例测试"""

    def test_get_review_cache_singleton(self):
        """测试全局缓存单例"""
        cache1 = get_review_cache()
        cache2 = get_review_cache()

        # 应该是同一个实例
        assert cache1 is cache2

    def test_get_review_cache_persistence(self):
        """测试全局缓存持久性"""
        cache = get_review_cache()

        # 设置缓存
        cache.set("test.py", "diff", "result", "python")

        # 获取同一个实例
        same_cache = get_review_cache()
        result = same_cache.get("test.py", "diff", "python")

        assert result == "result"


class TestCachedReviewDecorator:
    """缓存装饰器测试"""

    def test_cached_review_decorator_hit(self):
        """测试缓存装饰器命中"""
        cache = ReviewCache()
        call_count = 0

        @cached_review
        def review_code(file_path: str, diff_content: str) -> str:
            nonlocal call_count
            call_count += 1
            return f"Review of {file_path}"

        # 第一次调用应该执行函数
        result1 = review_code("test.py", "diff content")
        assert result1 == "Review of test.py"
        assert call_count == 1

        # 第二次调用应该从缓存获取
        result2 = review_code("test.py", "diff content")
        assert result2 == "Review of test.py"
        assert call_count == 1  # 不应该再次调用

    def test_cached_review_decorator_miss(self):
        """测试缓存装饰器未命中"""
        cache = ReviewCache()
        call_count = 0

        @cached_review
        def review_code(file_path: str, diff_content: str) -> str:
            nonlocal call_count
            call_count += 1
            return f"Review of {file_path}"

        # 不同参数应该调用函数
        result1 = review_code("test.py", "diff1")
        assert call_count == 1

        result2 = review_code("test.py", "diff2")
        assert call_count == 2

        result3 = review_code("other.py", "diff1")
        assert call_count == 3

    def test_cached_review_decorator_with_args(self):
        """测试缓存装饰器带额外参数"""
        cache = ReviewCache()
        call_count = 0

        @cached_review
        def review_code(file_path: str, diff_content: str, extra: str = "") -> str:
            nonlocal call_count
            call_count += 1
            return f"Review: {file_path} ({extra})"

        # 第一次调用
        result1 = review_code("test.py", "diff", extra="verbose")
        assert result1 == "Review: test.py (verbose)"
        assert call_count == 1

        # 缓存命中
        result2 = review_code("test.py", "diff", extra="verbose")
        assert call_count == 1

        # 不同 extra 参数
        result3 = review_code("test.py", "diff", extra="brief")
        assert call_count == 2
