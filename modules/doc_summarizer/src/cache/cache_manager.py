
from pathlib import Path
from typing import Any, Optional, Dict
from functools import wraps
from .memory_cache import LRUCache
from .file_cache import FileCache, compute_file_hash, compute_string_hash
import logging

logger = logging.getLogger(__name__)


class CacheManager:
    """缓存管理器（两级缓存：内存+文件）"""

    _instance: Optional['CacheManager'] = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, config: Optional[Dict] = None):
        if hasattr(self, 'initialized'):
            return

        if config is None:
            config = {}

        # 直接从字典获取值，支持两种格式
        self.enabled = config.get('cache.enabled', config.get('enabled', True))
        self.max_memory_size = config.get('cache.max_memory_size', config.get('max_memory_size', 100))
        self.max_disk_size_mb = config.get('cache.max_disk_size_mb', config.get('max_disk_size_mb', 1024))
        self.ttl_days = config.get('cache.ttl_days', config.get('ttl_days', 7))

        self.memory_cache = LRUCache(max_size=self.max_memory_size)
        self.file_cache = FileCache(
            max_size_mb=self.max_disk_size_mb,
            ttl_days=self.ttl_days
        )
        self.initialized = True

        logger.info(f"缓存系统初始化完成: enabled={self.enabled}, TTL={self.ttl_days}天")

    def get(self, cache_key: str) -> Optional[Any]:
        """获取缓存（先查内存，再查文件）"""
        if not self.enabled:
            return None

        # 1. 查内存缓存
        mem_data = self.memory_cache.get(cache_key)
        if mem_data is not None:
            logger.debug(f"内存缓存命中: {cache_key[:50]}...")
            return mem_data

        # 2. 查文件缓存
        file_data = self.file_cache.get(cache_key)
        if file_data is not None:
            logger.debug(f"文件缓存命中: {cache_key[:50]}...")
            # 升级到内存缓存
            self.memory_cache.set(cache_key, file_data)
            return file_data

        return None

    def set(self, cache_key: str, data: Any) -> None:
        """设置缓存（同时写入两级）"""
        if not self.enabled:
            return

        self.memory_cache.set(cache_key, data)
        self.file_cache.set(cache_key, data)
        logger.debug(f"缓存写入: {cache_key[:50]}...")

    def invalidate(self, cache_key: str) -> None:
        """使缓存失效"""
        self.memory_cache.remove(cache_key)
        self.file_cache.remove(cache_key)

    def clear_all(self) -> None:
        """清空所有缓存"""
        self.memory_cache.clear()
        self.file_cache.clear()
        logger.info("所有缓存已清空")

    def has(self, cache_key: str) -> bool:
        """检查缓存是否存在"""
        if self.memory_cache.has(cache_key):
            return True
        return self.file_cache.has(cache_key)

    def stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        mem_stats = self.memory_cache.stats()
        file_stats = self.file_cache.stats()

        total_hits = mem_stats['hits'] + file_stats['hits']
        total_misses = mem_stats['misses'] + file_stats['misses']
        total = total_hits + total_misses
        hit_rate = total_hits / total if total > 0 else 0

        return {
            'enabled': self.enabled,
            'memory': mem_stats,
            'file': file_stats,
            'total': {
                'hits': total_hits,
                'misses': total_misses,
                'hit_rate': round(hit_rate, 4)
            }
        }


# ========== 辅助函数 ==========

def build_cache_key(prefix: str, *args, **kwargs) -> str:
    """构建缓存键"""
    key_parts = [prefix]
    for arg in args:
        if isinstance(arg, Path):
            key_parts.append(compute_file_hash(arg))
        elif isinstance(arg, str):
            key_parts.append(compute_string_hash(arg))
        else:
            key_parts.append(str(arg))

    # 添加关键字参数
    if kwargs:
        for k, v in sorted(kwargs.items()):
            key_parts.append(f"{k}:{v}")

    return ":".join(key_parts)


def cached_result(prefix: str = "cache", ttl: int = None):
    """缓存装饰器"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            cache_manager = CacheManager()

            if not cache_manager.enabled:
                return func(*args, **kwargs)

            # 构建缓存键
            cache_key = build_cache_key(prefix, *args, **kwargs)

            # 查缓存
            cached = cache_manager.get(cache_key)
            if cached is not None:
                logger.debug(f"缓存装饰器命中: {func.__name__}")
                return cached

            # 执行原函数
            result = func(*args, **kwargs)

            # 写入缓存
            cache_manager.set(cache_key, result)

            return result

        return wrapper
    return decorator


# ========== 单例实例 ==========

_cache_manager_instance: Optional[CacheManager] = None


def get_cache_manager(config: Optional[Dict] = None) -> CacheManager:
    """获取缓存管理器单例"""
    global _cache_manager_instance
    if _cache_manager_instance is None:
        _cache_manager_instance = CacheManager(config)
    return _cache_manager_instance

