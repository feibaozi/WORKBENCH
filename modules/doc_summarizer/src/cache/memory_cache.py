
from collections import OrderedDict
from threading import RLock
from typing import Any, Optional, Tuple, Dict


class LRUCache:
    """LRU缓存实现（最近最少使用策略）"""

    def __init__(self, max_size: int = 100):
        self.cache: OrderedDict[str, Any] = OrderedDict()
        self.max_size = max_size
        self.lock = RLock()
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Optional[Tuple[Any, bool]]:
        """获取缓存，返回(值, 是否命中)"""
        with self.lock:
            if key not in self.cache:
                self.misses += 1
                return None
            # 移到末尾表示最近使用
            self.cache.move_to_end(key)
            self.hits += 1
            return self.cache[key]

    def set(self, key: str, value: Any) -> None:
        """设置缓存"""
        with self.lock:
            if key in self.cache:
                self.cache.move_to_end(key)
            self.cache[key] = value
            # 超过大小限制，移除最久未使用的
            if len(self.cache) > self.max_size:
                self.cache.popitem(last=False)

    def clear(self) -> None:
        """清空缓存"""
        with self.lock:
            self.cache.clear()
            self.hits = 0
            self.misses = 0

    def remove(self, key: str) -> None:
        """移除指定键"""
        with self.lock:
            if key in self.cache:
                del self.cache[key]

    def has(self, key: str) -> bool:
        """检查键是否存在"""
        with self.lock:
            return key in self.cache

    def size(self) -> int:
        """当前缓存大小"""
        with self.lock:
            return len(self.cache)

    def stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self.lock:
            total = self.hits + self.misses
            return {
                "size": len(self.cache),
                "max_size": self.max_size,
                "hits": self.hits,
                "misses": self.misses,
                "total": total,
                "hit_rate": self.hits / total if total > 0 else 0
            }

