"""可拉伸文本编辑框组件"""
from PyQt5.QtWidgets import (
    QWidget, QTextEdit, QVBoxLayout, QSizePolicy
)
from PyQt5.QtCore import (
    Qt, QPoint, QSize, pyqtSignal
)
from PyQt5.QtGui import QCursor, QMouseEvent


class ResizableTextEdit(QWidget):
    """可拉伸的文本编辑框组件"""
    
    height_changed = pyqtSignal(int)
    
    def __init__(self, parent=None, min_height=100, max_height_ratio=0.7):
        super().__init__(parent)
        
        # 配置参数
        self.min_height = min_height
        self.max_height_ratio = max_height_ratio
        
        # 拖动状态
        self.is_resizing = False
        self.resize_start_y = 0
        self.resize_start_height = 0
        
        # 初始化UI
        self._init_ui()
        
        # 加载保存的高度
        self._load_height_preference()
    
    def _init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 文本编辑框
        self.text_edit = QTextEdit()
        self.text_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.text_edit.setMinimumHeight(self.min_height)
        layout.addWidget(self.text_edit)
        
        # 调整手柄
        self.resize_handle = QWidget()
        self.resize_handle.setFixedHeight(6)
        self.resize_handle.setStyleSheet("""
            QWidget {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #ccc, stop:1 #999);
                border-top: 1px solid #666;
                border-radius: 3px;
            }
            QWidget:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #aaa, stop:1 #777);
            }
        """)
        self.resize_handle.setCursor(QCursor(Qt.SizeVerCursor))
        layout.addWidget(self.resize_handle)
        
        # 设置初始高度
        self.setMinimumHeight(self.min_height + 6)
        
        # 安装事件过滤器
        self.resize_handle.installEventFilter(self)
        self.text_edit.installEventFilter(self)
    
    def setText(self, text):
        """设置文本内容"""
        self.text_edit.setPlainText(text)
    
    def toPlainText(self):
        """获取文本内容"""
        return self.text_edit.toPlainText()
    
    def setPlaceholderText(self, text):
        """设置占位符文本"""
        self.text_edit.setPlaceholderText(text)
    
    def eventFilter(self, obj, event):
        """事件过滤器"""
        if obj == self.resize_handle:
            if event.type() == QMouseEvent.MouseButtonPress:
                if event.button() == Qt.LeftButton:
                    self._start_resize(event.globalPos())
                    return True
            elif event.type() == QMouseEvent.MouseMove:
                if self.is_resizing:
                    self._do_resize(event.globalPos())
                    return True
            elif event.type() == QMouseEvent.MouseButtonRelease:
                if event.button() == Qt.LeftButton and self.is_resizing:
                    self._end_resize()
                    return True
        elif obj == self.text_edit:
            # 确保文本编辑框不会拦截鼠标释放事件
            if event.type() == QMouseEvent.MouseButtonRelease:
                if self.is_resizing:
                    self._end_resize()
                    return True
        return super().eventFilter(obj, event)
    
    def _start_resize(self, global_pos):
        """开始调整大小"""
        self.is_resizing = True
        self.resize_start_y = global_pos.y()
        self.resize_start_height = self.height()
        
        # 设置全局鼠标追踪
        self.setMouseTracking(True)
    
    def _do_resize(self, global_pos):
        """执行调整大小"""
        if not self.is_resizing:
            return
        
        # 计算高度变化
        delta_y = self.resize_start_y - global_pos.y()
        new_height = self.resize_start_height - delta_y
        
        # 计算最大允许高度
        max_height = int(self.parent().height() * self.max_height_ratio)
        min_height = self.min_height + 6  # 加上手柄高度
        
        # 限制高度范围
        new_height = max(min_height, min(new_height, max_height))
        
        # 设置新高度
        self.setFixedHeight(new_height)
        
        # 发送高度变化信号
        self.height_changed.emit(new_height)
    
    def _end_resize(self):
        """结束调整大小"""
        self.is_resizing = False
        self.setMouseTracking(False)
        
        # 保存高度偏好
        self._save_height_preference()
    
    def _load_height_preference(self):
        """加载保存的高度偏好"""
        try:
            import json
            import os
            
            config_path = os.path.expanduser("~/.doc_summarizer_config.json")
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    saved_height = config.get("prompt_edit_height", self.min_height + 6)
                    self.setFixedHeight(saved_height)
        except Exception:
            # 如果加载失败，使用默认高度
            self.setFixedHeight(self.min_height + 6)
    
    def _save_height_preference(self):
        """保存高度偏好"""
        try:
            import json
            import os
            
            config_path = os.path.expanduser("~/.doc_summarizer_config.json")
            
            # 读取现有配置
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
            else:
                config = {}
            
            # 更新高度配置
            config["prompt_edit_height"] = self.height()
            
            # 保存配置
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            # 保存失败不影响功能
            pass
    
    def resizeEvent(self, event):
        """窗口大小变化事件"""
        super().resizeEvent(event)
        
        # 如果当前高度超过新的最大允许高度，自动调整
        if not self.is_resizing:
            max_height = int(self.parent().height() * self.max_height_ratio)
            current_height = self.height()
            
            if current_height > max_height:
                self.setFixedHeight(max_height)
                self._save_height_preference()
    
    def get_text_edit(self):
        """获取内部文本编辑框对象"""
        return self.text_edit
