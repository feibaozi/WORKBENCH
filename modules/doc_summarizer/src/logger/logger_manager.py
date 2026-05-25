
from pathlib import Path
from typing import Optional
import logging
from logging.handlers import RotatingFileHandler
import sys

from .log_handlers import GUILogHandler


class LogManager:
    """日志管理器（单例模式）"""

    _instance: Optional['LogManager'] = None

    def __new__(cls, log_dir: Path = None):
        if not cls._instance:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, log_dir: Path = None):
        if hasattr(self, 'initialized'):
            return

        if log_dir is None:
            log_dir = Path.home() / ".doc_summarizer" / "logs"

        self.log_dir = log_dir
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger("doc_summarizer")
        self.logger.setLevel(logging.DEBUG)
        self.logger.propagate = False
        self.logger.handlers.clear()

        # 1. 控制台日志（INFO级别）
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s %(levelname)-8s: %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)

        # 2. 主文件日志（DEBUG级别，大小滚动）
        main_file_handler = RotatingFileHandler(
            self.log_dir / "app.log",
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=10,
            encoding='utf-8'
        )
        main_file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s [%(process)d:%(thread)d] %(levelname)-8s %(name)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        main_file_handler.setFormatter(file_formatter)
        self.logger.addHandler(main_file_handler)

        # 3. 错误日志单独记录（ERROR级别）
        error_file_handler = RotatingFileHandler(
            self.log_dir / "error.log",
            maxBytes=5 * 1024 * 1024,  # 5MB
            backupCount=5,
            encoding='utf-8'
        )
        error_file_handler.setLevel(logging.ERROR)
        error_file_handler.setFormatter(file_formatter)
        self.logger.addHandler(error_file_handler)

        # 4. GUI日志处理器（可选）
        self.gui_handler: Optional[GUILogHandler] = None

        self.initialized = True
        self.logger.info("=" * 60)
        self.logger.info("日志系统初始化完成")
        self.logger.info(f"日志目录: {self.log_dir}")
        self.logger.info("=" * 60)

    def get_logger(self) -> logging.Logger:
        """获取日志记录器"""
        return self.logger

    def get_gui_handler(self) -> Optional[GUILogHandler]:
        """获取GUI日志处理器"""
        return self.gui_handler

    def enable_gui_handler(self):
        """启用GUI日志处理器"""
        if self.gui_handler is None:
            self.gui_handler = GUILogHandler()
            self.gui_handler.setLevel(logging.DEBUG)
            formatter = logging.Formatter(
                '%(asctime)s %(levelname)-8s: %(message)s',
                datefmt='%H:%M:%S'
            )
            self.gui_handler.setFormatter(formatter)
            self.logger.addHandler(self.gui_handler)
            self.logger.info("GUI日志处理器已启用")

    def disable_gui_handler(self):
        """禁用GUI日志处理器"""
        if self.gui_handler is not None:
            self.logger.removeHandler(self.gui_handler)
            self.gui_handler.close()
            self.gui_handler = None
            self.logger.info("GUI日志处理器已禁用")

    def clear_gui_handler(self):
        """清空GUI日志"""
        if self.gui_handler is not None:
            self.gui_handler.clear()


# ========== 全局单例访问函数 ==========

_log_manager_instance: Optional[LogManager] = None


def get_log_manager(log_dir: Path = None) -> LogManager:
    """获取日志管理器单例"""
    global _log_manager_instance
    if _log_manager_instance is None:
        _log_manager_instance = LogManager(log_dir)
    return _log_manager_instance


def get_logger(name: str = None) -> logging.Logger:
    """获取日志记录器（快捷方式）"""
    manager = get_log_manager()
    if name:
        return manager.logger.getChild(name)
    return manager.logger

