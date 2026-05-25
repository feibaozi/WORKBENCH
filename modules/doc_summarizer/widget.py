from PyQt5.QtWidgets import QWidget, QVBoxLayout
from gui import DocSummarizerContent


class DocSummarizerWidget(QWidget):
    """文档智能总结系统"""
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.content = DocSummarizerContent(self)
        layout.addWidget(self.content)

    def on_deactivate(self):
        self.content.cleanup()
