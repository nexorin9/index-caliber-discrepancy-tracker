"""缓存模块 - LRU 内存缓存，避免重复计算相同指标的差异"""

import time
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any, Hashable


@dataclass
class CacheStats:
    """缓存统计"""
    hits: int = 0
    misses: int = 0
    evictions: int = 0

    @property
    def total(self) -> int:
        return self.hits + self.misses

    @property
    def hit_rate(self) -> float:
        total = self.total
        if total == 0:
            return 0.0
        return round(self.hits / total, 4)

    def to_dict(self) -> dict:
        return {
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
            "total": self.total,
            "hit_rate": self.hit_rate
        }


class CacheEntry:
    """缓存条目"""
    def __init__(self, key: Hashable, value: Any, ttl: int = 3600):
        self.key = key
        self.value = value
        self.created_at = time.time()
        self.ttl = ttl
        self.last_accessed = self.created_at
        self.access_count = 0

    def is_expired(self) -> bool:
        if self.ttl <= 0:
            return False
        return time.time() - self.created_at > self.ttl

    def access(self) -> Any:
        self.last_accessed = time.time()
        self.access_count += 1
        return self.value


class LRUCache:
    """基于 OrderedDict 的 LRU 缓存"""

    def __init__(self, max_size: int = 128, ttl: int = 3600):
        """
        初始化 LRU 缓存

        Args:
            max_size: 最大缓存条目数
            ttl: 过期时间（秒），0 表示永不过期
        """
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self._max_size = max_size
        self._ttl = ttl
        self._stats = CacheStats()

    def get(self, key: str) -> tuple[Any, bool]:
        """
        获取缓存值

        Args:
            key: 缓存键

        Returns:
            (value, found) 元组
        """
        entry = self._cache.get(key)
        if entry is None:
            self._stats.misses += 1
            return None, False

        if entry.is_expired():
            del self._cache[key]
            self._stats.misses += 1
            return None, False

        # 移动到末尾（最常使用）
        self._cache.move_to_end(key)
        self._stats.hits += 1
        return entry.access(), True

    def set(self, key: str, value: Any) -> None:
        """
        设置缓存值

        Args:
            key: 缓存键
            value: 缓存值
        """
        # 如果键已存在，更新并移动到末尾
        if key in self._cache:
            del self._cache[key]

        # 检查容量，需要淘汰
        while len(self._cache) >= self._max_size:
            self._cache.popitem(last=False)
            self._stats.evictions += 1

        # 添加新条目
        entry = CacheEntry(key=key, value=value, ttl=self._ttl)
        self._cache[key] = entry

    def clear(self) -> dict:
        """清空缓存并返回统计"""
        count = len(self._cache)
        self._cache.clear()
        stats = self._stats.to_dict()
        self._stats = CacheStats()
        return {"cleared": count, "stats": stats}

    def get_stats(self) -> dict:
        """获取缓存统计"""
        return {
            "size": len(self._cache),
            "max_size": self._max_size,
            "ttl": self._ttl,
            "stats": self._stats.to_dict()
        }

    def remove_expired(self) -> int:
        """移除所有过期条目，返回移除数量"""
        expired_keys = [
            k for k, v in self._cache.items()
            if v.is_expired()
        ]
        for key in expired_keys:
            del self._cache[key]
        return len(expired_keys)


def generate_cache_key(indicator_name: str, config: dict = None) -> str:
    """
    生成缓存键

    Args:
        indicator_name: 指标名称
        config: 配置字典（阈值等）

    Returns:
        缓存键字符串
    """
    if config is None:
        config = {}

    # 使用指标名和配置生成键
    key_parts = [indicator_name]

    # 添加阈值配置
    thresholds = config.get('thresholds', {})
    if thresholds:
        key_parts.append(f"major_{thresholds.get('major', 'default')}")
        key_parts.append(f"general_{thresholds.get('general', 'default')}")

    return "|".join(key_parts)


# 全局缓存实例
_global_cache: LRUCache | None = None


def get_global_cache(max_size: int = 128, ttl: int = 3600) -> LRUCache:
    """获取全局缓存实例"""
    global _global_cache
    if _global_cache is None:
        _global_cache = LRUCache(max_size=max_size, ttl=ttl)
    return _global_cache


def clear_global_cache() -> dict:
    """清空全局缓存"""
    global _global_cache
    if _global_cache is None:
        return {"cleared": 0, "stats": {}}
    result = _global_cache.clear()
    _global_cache = None
    return result