from PyQt5.QtWidgets import QWidget, QVBoxLayout
from .ui.main_window import OnePageContent


class OnePageWidget(QWidget):
    """一页通 - 金融产品文档自动化工具"""
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.content = OnePageContent(self)
        layout.addWidget(self.content)

    def on_deactivate(self):
        self.content.stop_batch_processor()
