from PyQt5.QtWidgets import (
    QWidget, QTabWidget, QVBoxLayout, QProgressBar, QMessageBox,
)
from PyQt5.QtCore import Qt
from .gui.compress_tab import CompressTab
from .gui.merge_tab import MergeTab
from .gui.split_tab import SplitTab


class PdfToolboxWidget(QWidget):
    """PDF工具箱: 压缩/合并/拆分"""
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)

        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)

        self.compress_tab = CompressTab(self)
        self.merge_tab = MergeTab(self)
        self.split_tab = SplitTab(self)

        self.tab_widget.addTab(self.compress_tab, 'PDF压缩')
        self.tab_widget.addTab(self.merge_tab, 'PDF合并')
        self.tab_widget.addTab(self.split_tab, 'PDF拆分')

    def show_error(self, message):
        QMessageBox.critical(self, '错误', message)

    def show_success(self, message):
        QMessageBox.information(self, '成功', message)
