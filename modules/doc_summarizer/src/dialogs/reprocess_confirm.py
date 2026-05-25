"""重新处理确认对话框"""
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame
)
from PyQt5.QtCore import Qt


class ReprocessConfirmDialog(QDialog):
    """重新处理确认对话框"""
    
    # 操作结果常量
    ACTION_REPROCESS = 1
    ACTION_CANCEL = 0
    ACTION_USE_CACHE = 2
    
    def __init__(self, processed_count, parent=None):
        super().__init__(parent)
        self.setWindowTitle("⚠️ 确认重新处理")
        self.setModal(True)
        self.setMinimumWidth(450)
        
        self._result_action = self.ACTION_CANCEL
        self._init_ui(processed_count)
    
    def _init_ui(self, processed_count):
        """初始化UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # 标题图标和说明
        title_label = QLabel()
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #333;")
        title_label.setText(f"⚠️ 检测到 {processed_count} 个已处理过的文件")
        layout.addWidget(title_label)
        
        # 说明文字
        desc_label = QLabel()
        desc_label.setStyleSheet("font-size: 13px; color: #666; line-height: 1.6;")
        desc_label.setText(
            "您选择的文件中包含已处理过的文件，重新处理将覆盖原有的处理结果。\n\n"
            "请选择以下操作之一："
        )
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)
        
        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        line.setStyleSheet("background-color: #e9ecef;")
        layout.addWidget(line)
        
        # 按钮区域
        button_layout = QVBoxLayout()
        button_layout.setSpacing(10)
        
        # 确认重新处理按钮（红色）
        reprocess_btn = QPushButton("🔄 确认重新处理")
        reprocess_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                padding: 12px 24px;
                border-radius: 8px;
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
            QPushButton:pressed {
                background-color: #a02622;
            }
        """)
        reprocess_btn.clicked.connect(self._on_reprocess)
        button_layout.addWidget(reprocess_btn)
        
        # 使用缓存按钮（蓝色）
        cache_btn = QPushButton("📋 生成已有版本")
        cache_btn.setStyleSheet("""
            QPushButton {
                background-color: #007bff;
                color: white;
                border: none;
                padding: 12px 24px;
                border-radius: 8px;
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #0069d9;
            }
            QPushButton:pressed {
                background-color: #005cbf;
            }
        """)
        cache_btn.clicked.connect(self._on_use_cache)
        button_layout.addWidget(cache_btn)
        
        # 取消按钮（灰色）
        cancel_btn = QPushButton("✖️ 取消")
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                padding: 12px 24px;
                border-radius: 8px;
                font-size: 14px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
            QPushButton:pressed {
                background-color: #4e555b;
            }
        """)
        cancel_btn.clicked.connect(self._on_cancel)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
        
        # 操作影响说明
        info_label = QLabel()
        info_label.setStyleSheet("font-size: 12px; color: #868e96;")
        info_label.setText(
            "<span style='color: #dc3545;'>• 重新处理</span> - 将消耗API调用并覆盖原结果\n"
            "<span style='color: #007bff;'>• 生成已有版本</span> - 使用缓存，不消耗API\n"
            "<span style='color: #6c757d;'>• 取消</span> - 保持现状"
        )
        layout.addWidget(info_label)
        
        self.setLayout(layout)
    
    def _on_reprocess(self):
        """确认重新处理"""
        self._result_action = self.ACTION_REPROCESS
        self.accept()
    
    def _on_use_cache(self):
        """使用缓存生成"""
        self._result_action = self.ACTION_USE_CACHE
        self.accept()
    
    def _on_cancel(self):
        """取消操作"""
        self._result_action = self.ACTION_CANCEL
        self.reject()
    
    def get_action(self):
        """获取用户选择的操作"""
        return self._result_action
