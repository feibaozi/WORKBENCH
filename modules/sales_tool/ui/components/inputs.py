import os
from PyQt5.QtWidgets import (QFrame, QLabel, QVBoxLayout, QHBoxLayout,
                                QPushButton, QFileDialog)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QDragEnterEvent, QDropEvent


class DragDropZone(QFrame):
    file_dropped = pyqtSignal(str)

    def __init__(self, theme_manager, parent=None):
        super().__init__(parent)
        self._theme = theme_manager
        self._file_path = None
        self.setAcceptDrops(True)
        self._build()
        self._apply_theme()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 14, 12, 14)
        layout.setAlignment(Qt.AlignCenter)

        self._label = QLabel("\U0001f4c2  拖拽 dataall.xlsx 到此处")
        self._label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self._label)
        self.setMinimumHeight(90)

    def _apply_theme(self):
        c = self._theme.colors
        self.setStyleSheet(f"""
            QFrame#{self.__class__.__name__} {{
                background-color: {c["bg_tertiary"]};
                border: 2px dashed {c["border"]};
                border-radius: 12px;
            }}
        """)
        self.setObjectName(self.__class__.__name__)
        if self._file_path:
            self._label.setStyleSheet(f"color: {c['accent_primary']}; font-size: 13px; font-weight: bold;")
        else:
            self._label.setStyleSheet(f"color: {c['text_tertiary']}; font-size: 13px;")

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.toLocalFile().lower().endswith('.xlsx'):
                    event.acceptProposedAction()
                    c = self._theme.colors
                    self.setStyleSheet(f"""
                        QFrame#{self.__class__.__name__} {{
                            background-color: {c["bg_hover"]};
                            border: 2px solid {c["accent_primary"]};
                            border-radius: 12px;
                        }}
                    """)
                    return
        event.ignore()

    def dragLeaveEvent(self, event):
        self._apply_theme()

    def dropEvent(self, event: QDropEvent):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path.lower().endswith('.xlsx'):
                self.set_file(path)
                self.file_dropped.emit(path)
                return
        self._apply_theme()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._browse()

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择销售数据文件", "",
            "Excel文件 (*.xlsx);;所有文件 (*.*)"
        )
        if path:
            self.set_file(path)
            self.file_dropped.emit(path)

    @property
    def file_path(self):
        return self._file_path

    def set_file(self, path: str):
        if path and os.path.isfile(path) and path.lower().endswith('.xlsx'):
            self._file_path = path
            name = os.path.basename(path)
            self._label.setText(f"\U0001f4ca  {name}")
        else:
            self._file_path = None
            self._label.setText("\U0001f4c2  拖拽 dataall.xlsx 到此处")
        self._apply_theme()

    def clear(self):
        self._file_path = None
        self._label.setText("\U0001f4c2  拖拽 dataall.xlsx 到此处")
        self._apply_theme()


class ModeSelector(QFrame):
    mode_changed = pyqtSignal(str)

    def __init__(self, theme_manager, parent=None):
        super().__init__(parent)
        self._theme = theme_manager
        self._current_mode = "daily"
        self._build()
        self._apply_theme()

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        header = QLabel("处理模式")
        header.setStyleSheet("font-size: 14px; font-weight: bold;")
        layout.addWidget(header)

        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(0, 0, 0, 0)
        btn_layout.setSpacing(10)

        self._daily_btn = QPushButton("\u2600  日度打款处理")
        self._daily_btn.setFixedHeight(46)
        self._daily_btn.setCursor(Qt.PointingHandCursor)
        self._daily_btn.clicked.connect(lambda: self._select("daily"))
        btn_layout.addWidget(self._daily_btn)

        self._weekly_btn = QPushButton("\U0001f4c5  周度认申赎处理")
        self._weekly_btn.setFixedHeight(46)
        self._weekly_btn.setCursor(Qt.PointingHandCursor)
        self._weekly_btn.clicked.connect(lambda: self._select("weekly"))
        btn_layout.addWidget(self._weekly_btn)

        layout.addLayout(btn_layout)

    def _apply_theme(self, mode=None):
        c = self._theme.colors
        self.setStyleSheet(f"background-color: transparent; border: none;")
        mode = mode or self._current_mode

        if mode == "daily":
            self._daily_btn.setStyleSheet(
                f"background-color: {c['accent_primary']}; color: {c['text_inverse']}; "
                f"border: none; border-radius: 10px; font-size: 14px; font-weight: bold;"
            )
            self._weekly_btn.setStyleSheet(
                f"background-color: {c['bg_tertiary']}; color: {c['text_secondary']}; "
                f"border: none; border-radius: 10px; font-size: 14px; font-weight: bold;"
            )
        else:
            self._weekly_btn.setStyleSheet(
                f"background-color: {c['accent_primary']}; color: {c['text_inverse']}; "
                f"border: none; border-radius: 10px; font-size: 14px; font-weight: bold;"
            )
            self._daily_btn.setStyleSheet(
                f"background-color: {c['bg_tertiary']}; color: {c['text_secondary']}; "
                f"border: none; border-radius: 10px; font-size: 14px; font-weight: bold;"
            )

    def _select(self, mode: str):
        self._current_mode = mode
        self._apply_theme(mode)
        self.mode_changed.emit(mode)

    @property
    def current_mode(self) -> str:
        return self._current_mode

    def set_mode(self, mode: str):
        self._select(mode)


class FileCard(QFrame):
    file_cleared = pyqtSignal()

    def __init__(self, theme_manager, label_text="", parent=None):
        super().__init__(parent)
        self._theme = theme_manager
        self._file_path = None
        self._build(label_text)
        self._apply_theme()

    def _build(self, label_text):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        self._title = QLabel(label_text)
        self._title.setStyleSheet("font-size: 13px; font-weight: bold;")
        layout.addWidget(self._title)

        row_layout = QHBoxLayout()
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(8)

        self._path_label = QLabel("未选择文件")
        self._path_label.setStyleSheet("font-size: 13px;")
        row_layout.addWidget(self._path_label, 1)

        self._browse_btn = QPushButton("\U0001f4c2 浏览")
        self._browse_btn.setFixedSize(70, 30)
        self._browse_btn.setCursor(Qt.PointingHandCursor)
        self._browse_btn.clicked.connect(self._browse)
        row_layout.addWidget(self._browse_btn)

        self._clear_btn = QPushButton("\u2715 清除")
        self._clear_btn.setFixedSize(70, 30)
        self._clear_btn.setCursor(Qt.PointingHandCursor)
        self._clear_btn.clicked.connect(self._clear)
        self._clear_btn.hide()
        row_layout.addWidget(self._clear_btn)

        layout.addLayout(row_layout)

    def _apply_theme(self):
        c = self._theme.colors
        self.setStyleSheet(f"""
            QFrame#{self.__class__.__name__} {{
                background-color: {c["bg_secondary"]};
                border: 1px solid {c["border"]};
                border-radius: 12px;
            }}
        """)
        self.setObjectName(self.__class__.__name__)
        self._title.setStyleSheet(f"color: {c['text_primary']}; font-size: 13px; font-weight: bold;")
        self._browse_btn.setStyleSheet(
            f"background-color: {c['bg_tertiary']}; color: {c['text_secondary']}; "
            f"border: none; border-radius: 8px; font-size: 12px;"
        )
        self._clear_btn.setStyleSheet(
            f"background-color: {c['accent_danger_bg']}; color: {c['accent_danger']}; "
            f"border: none; border-radius: 8px; font-size: 12px;"
        )
        if self._file_path:
            self._path_label.setStyleSheet(f"color: {c['accent_primary']}; font-size: 13px;")
        else:
            self._path_label.setStyleSheet(f"color: {c['text_tertiary']}; font-size: 13px;")

    @property
    def file_path(self):
        return self._file_path

    def set_file(self, path: str):
        if path and os.path.isfile(path):
            self._file_path = path
            self._path_label.setText(os.path.basename(path))
            self._clear_btn.show()
        else:
            self._file_path = None
            self._path_label.setText("未选择文件")
            self._clear_btn.hide()
        self._apply_theme()

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择文件", "",
            "Excel文件 (*.xlsx);;所有文件 (*.*)"
        )
        if path:
            self.set_file(path)

    def _clear(self):
        self.set_file(None)
        self.file_cleared.emit()
