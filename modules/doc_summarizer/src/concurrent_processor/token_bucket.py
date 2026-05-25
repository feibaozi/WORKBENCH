
import time
import threading
from typing import Optional


class TokenBucket:
    """令牌桶限流器 - 用于控制API调用频率"""
    
    def __init__(self, rate: float = 1.0, capacity: int = 5):
        """
        初始化令牌桶
        
        Args:
            rate: 每秒添加的令牌数 (QPS)
            capacity: 桶的最大容量
        """
        self.rate = rate
        self.capacity = capacity
        self.tokens = capacity
        self.last_refill = time.time()
        self.lock = threading.Lock()
        
    def _refill(self):
        """补充令牌（内部使用，需在锁内调用）"""
        now = time.time()
        elapsed = now - self.last_refill
        self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)
        self.last_refill = now
        
    def acquire(self, timeout: Optional[float] = None) -> bool:
        """
        获取令牌
        
        Args:
            timeout: 超时时间（秒），None表示无限等待
            
        Returns:
            是否成功获取
        """
        start_time = time.time()
        with self.lock:
            while True:
                self._refill()
                if self.tokens >= 1:
                    self.tokens -= 1
                    return True
                    
                if timeout is not None:
                    elapsed = time.time() - start_time
                    if elapsed >= timeout:
                        return False
                    # 计算下次需要等待的时间
                    wait_time = (1 - self.tokens) / self.rate
                    wait_time = min(wait_time, timeout - elapsed)
                else:
                    wait_time = (1 - self.tokens) / self.rate
                
                # 释放锁，让其他线程有机会获取
                self.lock.release()
                time.sleep(wait_time)
                self.lock.acquire()
                
    def try_acquire(self) -> bool:
        """
        尝试立即获取令牌，不等待
        
        Returns:
            是否成功获取
        """
        with self.lock:
            self._refill()
            if self.tokens >= 1:
                self.tokens -= 1
                return True
            return False
