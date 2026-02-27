"""代码审查缓存模块"""
import hashlib
import threading
from collections import OrderedDict
from typing import Any


class ReviewCache:
    """代码审查结果缓存"""

    def __init__(self, max_size: int = 1000):
        """
        初始化缓存

        Args:
            max_size: 最大缓存条目数
        """
        self._cache: OrderedDict[str, str] = OrderedDict()
        self._max_size = max_size
        self._lock = threading.RLock()
        self._hits = 0
        self._misses = 0

    def _generate_key(self, prefix: str, diffs_text: str, prompt_key: str) -> str:
        """
        生成缓存键

        Args:
            prefix: 键前缀
            diffs_text: 代码差异文本
            prompt_key: 提示词键

        Returns:
            缓存键
        """
        # 使用哈希避免键过长
        content = f"{prefix}:{prompt_key}:{diffs_text}"
        return hashlib.sha256(content.encode()).hexdigest()

    def get(self, prefix: str, diffs_text: str, prompt_key: str) -> str | None:
        """
        获取缓存结果

        Args:
            prefix: 键前缀
            diffs_text: 代码差异文本
            prompt_key: 提示词键

        Returns:
            缓存的审查结果，如果不存在则返回 None
        """
        key = self._generate_key(prefix, diffs_text, prompt_key)

        with self._lock:
            if key in self._cache:
                # LRU: 将访问的条目移到末尾
                self._cache.move_to_end(key)
                self._hits += 1
                return self._cache[key]

            self._misses += 1
            return None

    def set(self, prefix: str, diffs_text: str, result: str, prompt_key: str) -> None:
        """
        设置缓存结果

        Args:
            prefix: 键前缀
            diffs_text: 代码差异文本
            result: 审查结果
            prompt_key: 提示词键
        """
        if not result:
            return

        key = self._generate_key(prefix, diffs_text, prompt_key)

        with self._lock:
            # 如果键已存在，更新并移到末尾
            if key in self._cache:
                self._cache.move_to_end(key)
            else:
                # 检查是否超过最大容量
                if len(self._cache) >= self._max_size:
                    # 删除最旧的条目（第一个）
                    self._cache.popitem(last=False)

            self._cache[key] = result

    def clear(self) -> None:
        """清空缓存"""
        with self._lock:
            self._cache.clear()
            self._hits = 0
            self._misses = 0

    def size(self) -> int:
        """获取当前缓存大小"""
        with self._lock:
            return len(self._cache)

    def stats(self) -> dict[str, Any]:
        """
        获取缓存统计信息

        Returns:
            包含缓存统计的字典
        """
        with self._lock:
            total = self._hits + self._misses
            hit_rate = self._hits / total if total > 0 else 0

            return {
                "size": len(self._cache),
                "max_size": self._max_size,
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": hit_rate,
            }

    def remove(self, prefix: str, diffs_text: str, prompt_key: str) -> bool:
        """
        移除指定的缓存条目

        Args:
            prefix: 键前缀
            diffs_text: 代码差异文本
            prompt_key: 提示词键

        Returns:
            是否成功移除
        """
        key = self._generate_key(prefix, diffs_text, prompt_key)

        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False
