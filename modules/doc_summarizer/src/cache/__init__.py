
if __name__ == "__main__":
    import sys
    print("❌ 请不要直接运行此文件！")
    print("✅ 请运行: python main.py")
    sys.exit(1)

from .memory_cache import LRUCache
from .file_cache import FileCache, compute_file_hash, compute_string_hash
from .cache_manager import CacheManager

__all__ = ["LRUCache", "FileCache", "CacheManager", "compute_file_hash", "compute_string_hash"]

