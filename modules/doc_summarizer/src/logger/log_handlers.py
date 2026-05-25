
from typing import List, Dict, Any
from PyQt5.QtCore import QObject, pyqtSignal
import logging


class LogRecord:
    """单条日志记录"""
    def __init__(self, level: str, message: str, timestamp: str):
        self.level = level
        self.message = message
        self.timestamp = timestamp


class GUILogHandler(logging.Handler, QObject):
    """GUI日志处理器 - 发送日志信号用于界面更新"""

    log_signal = pyqtSignal(str, str)  # (level, message)
    logs: List[LogRecord]

    def __init__(self):
        logging.Handler.__init__(self)
        QObject.__init__(self)
        self.logs = []
        self.max_logs = 1000
        self._closed = False
    
    def close(self):
        """安全关闭处理器"""
        self._closed = True
        super().close()

    def emit(self, record: logging.LogRecord):
        if self._closed:
            return
        try:
            message = self.format(record)
            self.log_signal.emit(record.levelname, message)

            # 使用logging模块的格式化工具来获取时间戳
            import time
            timestamp = time.strftime('%H:%M:%S', time.localtime(record.created))
            
            log_record = LogRecord(
                level=record.levelname,
                message=message,
                timestamp=timestamp
            )
            self.logs.append(log_record)

            if len(self.logs) > self.max_logs:
                self.logs = self.logs[-self.max_logs:]

        except Exception:
            if not self._closed:
                self.handleError(record)

    def clear(self):
        """清空日志记录"""
        self.logs = []

    def get_logs(self, level_filter: str = None, limit: int = 100) -> List[LogRecord]:
        """获取日志记录（可选过滤）"""
        if level_filter and level_filter != "ALL":
            filtered_logs = [log for log in self.logs if log.level == level_filter]
        else:
            filtered_logs = self.logs.copy()

        if limit > 0:
            return filtered_logs[-limit:]

        return filtered_logs


# 日志级别颜色映射（用于GUI）
LOG_LEVEL_COLORS: Dict[str, str] = {
    'DEBUG': '#6b7280',
    'INFO': '#2563eb',
    'WARNING': '#f59e0b',
    'ERROR': '#dc2626',
    'CRITICAL': '#991b1b'
}

# 日志级别列表
LOG_LEVELS: List[str] = ['ALL', 'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']

