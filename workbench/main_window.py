from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QStackedWidget, QSplitter, QLabel, QStatusBar, QButtonGroup,
    QApplication,
)
from PyQt5.QtCore import Qt
from .styles import SIDEBAR_STYLE, SHARED_STYLE


class WorkbenchWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Workbench - 工具工作台")
        self.setGeometry(100, 100, 1200, 800)

        self.setStyleSheet(SHARED_STYLE + SIDEBAR_STYLE)

        splitter = QSplitter(Qt.Horizontal)

        self.sidebar = self._create_sidebar()
        splitter.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        splitter.addWidget(self.stack)
        splitter.setSizes([200, 1000])
        splitter.setStretchFactor(1, 1)

        self.setCentralWidget(splitter)

        self.statusbar = QStatusBar()
        self.setStatusBar(self.statusbar)
        self.statusbar.showMessage("就绪")

        self._tool_ids = []
        self._sidebar_buttons = []

    def _create_sidebar(self):
        widget = QWidget()
        widget.setObjectName("sidebar")
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        title = QLabel("Workbench")
        title.setObjectName("sidebar-title")
        layout.addWidget(title)

        self.btn_group = QButtonGroup()
        self.btn_group.setExclusive(True)
        self.btn_layout = layout

        layout.addStretch()
        return widget

    def register_tool(self, tool_id, content_widget, display_name):
        self._tool_ids.append(tool_id)
        self.stack.addWidget(content_widget)

        idx = self._tool_ids.index(tool_id)
        btn = QPushButton(f"  {display_name}")
        btn.setCheckable(True)
        btn.setMinimumHeight(48)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setProperty("class", "tool-btn")
        # Inject into layout before the stretch
        self.btn_layout.insertWidget(len(self._tool_ids) - 1, btn)

        self.btn_group.addButton(btn, idx)
        self._sidebar_buttons.append(btn)

        btn.clicked.connect(lambda checked, i=idx: self._on_tool_selected(i))

        if idx == 0:
            btn.setChecked(True)

        self.statusbar.showMessage(f"已加载: {display_name}")

    def _on_tool_selected(self, idx):
        self.stack.setCurrentIndex(idx)
        name = self._tool_ids[idx]
        self.statusbar.showMessage(f"当前工具: {name}")
