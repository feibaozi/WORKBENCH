
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton,
    QComboBox, QLabel, QSplitter
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QTextCursor
from typing import Optional
import logging

from .logger_manager import LogManager
from .log_handlers import LOG_LEVELS, LOG_LEVEL_COLORS


class LogViewerDialog(QDialog):
    """日志查看器对话框"""

    def __init__(self, log_manager: LogManager, parent=None):
        super().__init__(parent)
        self.log_manager = log_manager
        self.gui_handler = log_manager.get_gui_handler()

        self.setWindowTitle("📋 日志查看器")
        self.setMinimumSize(800, 600)
        self._init_ui()
        self._connect_signals()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # 顶部工具栏
        toolbar = QHBoxLayout()

        # 级别过滤
        toolbar.addWidget(QLabel("级别过滤:"))
        self.level_combo = QComboBox()
        self.level_combo.addItems(LOG_LEVELS)
        self.level_combo.setCurrentText("ALL")
        self.level_combo.currentTextChanged.connect(self._refresh_logs)
        toolbar.addWidget(self.level_combo)

        toolbar.addStretch()

        # 刷新按钮
        self.refresh_btn = QPushButton("🔄 刷新")
        self.refresh_btn.clicked.connect(self._refresh_logs)
        toolbar.addWidget(self.refresh_btn)

        # 清空显示按钮
        self.clear_display_btn = QPushButton("清空显示")
        self.clear_display_btn.clicked.connect(self._clear_display)
        toolbar.addWidget(self.clear_display_btn)

        # 打开日志目录按钮
        self.open_log_dir_btn = QPushButton("📂 打开日志目录")
        self.open_log_dir_btn.clicked.connect(self._open_log_dir)
        toolbar.addWidget(self.open_log_dir_btn)

        layout.addLayout(toolbar)

        # 日志显示区域
        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        self.log_display.setFont(QFont("Consolas", 10))

        # 统计标签
        self.stats_label = QLabel("就绪")
        self.stats_label.setStyleSheet("color: #6b7280; padding: 4px;")

        # 垂直分割
        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(self.log_display)
        splitter.addWidget(self.stats_label)

        layout.addWidget(splitter)

        # 初始加载
        self._refresh_logs()

    def _connect_signals(self):
        """连接信号槽"""
        if self.gui_handler:
            self.gui_handler.log_signal.connect(self._append_log)

    def _append_log(self, level: str, message: str):
        """追加单条日志到显示"""
        color = LOG_LEVEL_COLORS.get(level, '#000000')

        # 获取当前光标，移到末尾
        cursor = self.log_display.textCursor()
        cursor.movePosition(QTextCursor.End)

        # 设置颜色
        char_format = cursor.charFormat()
        from PyQt5.QtGui import QColor
        char_format.setForeground(QColor(color))
        cursor.setCharFormat(char_format)

        cursor.insertText(f"{message}\n")

        # 更新统计
        self._update_stats()

    def _refresh_logs(self):
        """刷新日志显示"""
        self.log_display.clear()

        if not self.gui_handler:
            self.stats_label.setText("⚠️ GUI日志处理器未启用")
            return

        level_filter = self.level_combo.currentText()
        logs = self.gui_handler.get_logs(level_filter, limit=500)

        # 显示所有日志
        from PyQt5.QtGui import QColor

        for log in logs:
            color = LOG_LEVEL_COLORS.get(log.level, '#000000')

            cursor = self.log_display.textCursor()
            cursor.movePosition(QTextCursor.End)

            char_format = cursor.charFormat()
            char_format.setForeground(QColor(color))
            cursor.setCharFormat(char_format)
            cursor.insertText(f"{log.timestamp} {log.level:<8} {log.message}\n")

        self._update_stats()

    def _update_stats(self):
        """更新统计信息"""
        if not self.gui_handler:
            return

        total_logs = len(self.gui_handler.logs)

        counts = {level: 0 for level in ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']}
        for log in self.gui_handler.logs:
            if log.level in counts:
                counts[log.level] += 1

        stats_text = f"总计: {total_logs} | INFO: {counts['INFO']} | WARN: {counts['WARNING']} | ERROR: {counts['ERROR']}"
        self.stats_label.setText(stats_text)

    def _clear_display(self):
        """清空显示（不删除日志文件）"""
        self.log_display.clear()

    def _open_log_dir(self):
        """打开日志目录"""
        import os
        import platform
        path = str(self.log_manager.log_dir)

        if platform.system() == 'Windows':
            os.startfile(path)
        elif platform.system() == 'Darwin':
            import subprocess
            subprocess.call(['open', path])
        else:
            import subprocess
            subprocess.call(['xdg-open', path])

