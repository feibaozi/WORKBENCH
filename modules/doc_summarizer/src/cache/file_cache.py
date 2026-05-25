
from pathlib import Path
from datetime import datetime, timedelta
import json
import hashlib
from typing import Any, Optional, Dict


class FileCache:
    """文件系统缓存实现"""

    def __init__(self, cache_dir: Path = None, max_size_mb: int = 1024, ttl_days: int = 7):
        if cache_dir is None:
            cache_dir = Path.home() / ".document_summarizer" / "cache"

        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.ttl_days = ttl_days
        self.hits = 0
        self.misses = 0

    def _get_cache_path(self, cache_key: str) -> Path:
        """获取缓存文件路径（分目录存储，避免单目录文件过多）"""
        prefix = cache_key[:2]
        return self.cache_dir / prefix / f"{cache_key}.json"

    def get(self, cache_key: str) -> Optional[Any]:
        """从文件缓存中获取值"""
        cache_path = self._get_cache_path(cache_key)

        if not cache_path.exists():
            self.misses += 1
            return None

        # 检查是否过期
        mtime = datetime.fromtimestamp(cache_path.stat().st_mtime)
        age = (datetime.now() - mtime).days

        if age > self.ttl_days:
            self.misses += 1
            try:
                cache_path.unlink(missing_ok=True)
            except Exception:
                pass
            return None

        # 读取缓存
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.hits += 1
            return data
        except Exception:
            self.misses += 1
            return None

    def set(self, cache_key: str, data: Any) -> None:
        """写入文件缓存"""
        cache_path = self._get_cache_path(cache_key)
        cache_path.parent.mkdir(parents=True, exist_ok=True)

        # 原子写入：先写临时文件，再重命名
        temp_path = cache_path.parent / f".{cache_path.name}.tmp"
        try:
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False)

            temp_path.rename(cache_path)

            # 写入后检查大小，超过则清理
            self._enforce_size_limit()

        except Exception:
            try:
                temp_path.unlink(missing_ok=True)
            except Exception:
                pass

    def _enforce_size_limit(self) -> None:
        """LRU策略清理空间（最后修改时间排序）"""
        try:
            cache_files = []
            total_size = 0

            # 扫描所有缓存文件
            for f in self.cache_dir.rglob("*.json"):
                if not f.is_file():
                    continue
                try:
                    stat = f.stat()
                    cache_files.append((stat.st_mtime, stat.st_size, f))
                    total_size += stat.st_size
                except Exception:
                    pass

            # 超过大小限制，删除最旧的文件
            if total_size > self.max_size_bytes:
                # 按修改时间排序（最旧的在前）
                cache_files.sort(key=lambda x: x[0])

                to_delete = total_size - self.max_size_bytes * 0.9  # 降到90%
                deleted = 0

                for mtime, size, f in cache_files:
                    if deleted >= to_delete:
                        break
                    try:
                        f.unlink()
                        deleted += size
                    except Exception:
                        pass

        except Exception:
            pass

    def clear(self) -> None:
        """清空所有缓存"""
        try:
            for f in self.cache_dir.rglob("*.json"):
                if f.is_file():
                    try:
                        f.unlink()
                    except Exception:
                        pass
        except Exception:
            pass

    def remove(self, cache_key: str) -> None:
        """删除指定缓存"""
        try:
            path = self._get_cache_path(cache_key)
            path.unlink(missing_ok=True)
        except Exception:
            pass

    def has(self, cache_key: str) -> bool:
        """检查缓存是否存在"""
        return self._get_cache_path(cache_key).exists()

    def stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        total_size = 0
        file_count = 0

        try:
            for f in self.cache_dir.rglob("*.json"):
                if f.is_file():
                    try:
                        total_size += f.stat().st_size
                        file_count += 1
                    except Exception:
                        pass
        except Exception:
            pass

        return {
            "file_count": file_count,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / 1024 / 1024, 2),
            "hits": self.hits,
            "misses": self.misses,
            "max_size_mb": self.max_size_bytes / 1024 / 1024
        }


def compute_file_hash(file_path: Path) -> str:
    """计算文件内容SHA-256哈希"""
    sha256_hash = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            # 分块读取大文件
            for byte_block in iter(lambda: f.read(8192), b""):
                sha256_hash.update(byte_block)
    except Exception:
        # 如果读取失败，用文件属性计算
        stat = file_path.stat()
        hash_str = f"{file_path}{stat.st_mtime}{stat.st_size}".encode()
        return hashlib.sha256(hash_str).hexdigest()
    return sha256_hash.hexdigest()


def compute_string_hash(s: str) -> str:
    """计算字符串SHA-256哈希"""
    return hashlib.sha256(s.encode('utf-8')).hexdigest()

