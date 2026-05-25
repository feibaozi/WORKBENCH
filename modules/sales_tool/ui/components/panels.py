from PyQt5.QtWidgets import (QFrame, QLabel, QVBoxLayout, QHBoxLayout,
                                QPushButton, QProgressBar, QTextEdit)
from PyQt5.QtCore import Qt
import os


def _hbox(spacing=8):
    layout = QHBoxLayout()
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(spacing)
    return layout


def _vbox(spacing=4):
    layout = QVBoxLayout()
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(spacing)
    return layout


def _btn(text, fixed_width=None, fixed_height=32):
    btn = QPushButton(text)
    btn.setCursor(Qt.PointingHandCursor)
    if fixed_width:
        btn.setFixedWidth(fixed_width)
    btn.setFixedHeight(fixed_height)
    return btn


class ProgressPanel(QFrame):
    def __init__(self, theme_manager, parent=None):
        super().__init__(parent)
        self._theme = theme_manager
        self._log_lines = []
        self._build()
        self._apply_theme()

    def _build(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 14, 16, 16)
        main_layout.setSpacing(8)

        header = QLabel("\U0001f4e1  处理进度")
        header.setObjectName("panelHeader")
        main_layout.addWidget(header)

        self._progress_bar = QProgressBar()
        self._progress_bar.setFixedHeight(8)
        self._progress_bar.setTextVisible(False)
        self._progress_bar.setRange(0, 100)
        main_layout.addWidget(self._progress_bar)

        self._status_label = QLabel("准备就绪")
        self._status_label.setObjectName("statusLabel")
        main_layout.addWidget(self._status_label)

        self._log_text = QTextEdit()
        self._log_text.setReadOnly(True)
        self._log_text.setFixedHeight(80)
        self._log_text.setObjectName("logText")
        main_layout.addWidget(self._log_text)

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
        header = self.findChild(QLabel, "panelHeader")
        if header:
            header.setStyleSheet(f"color: {c['text_primary']}; font-size: 13px; font-weight: bold;")
        self._status_label.setStyleSheet(f"color: {c['text_secondary']}; font-size: 13px;")
        self._log_text.setStyleSheet(
            f"background-color: {c['bg_tertiary']}; color: {c['text_secondary']}; "
            f"border: none; border-radius: 8px; font-size: 12px; font-family: Consolas;"
        )
        self._progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: {c["progress_bg"]};
                border: none;
                border-radius: 4px;
            }}
            QProgressBar::chunk {{
                background-color: {c["accent_primary"]};
                border-radius: 4px;
            }}
        """)

    def update_progress(self, progress: int, message: str):
        self._progress_bar.setValue(progress)
        self._status_label.setText(message)
        self._append_log(message)

    def set_status(self, message: str):
        self._status_label.setText(message)
        self._append_log(message)

    def _append_log(self, message: str):
        self._log_lines.append(f"  {message}")
        if len(self._log_lines) > 50:
            self._log_lines = self._log_lines[-50:]
        self._log_text.setPlainText("\n".join(self._log_lines))

    def reset(self):
        self._progress_bar.setValue(0)
        self._status_label.setText("准备就绪")
        self._log_lines.clear()
        self._log_text.clear()


class ResultPanel(QFrame):
    def __init__(self, theme_manager, parent=None):
        super().__init__(parent)
        self._theme = theme_manager
        self._output_path = None
        self._main_layout = QVBoxLayout(self)
        self._main_layout.setContentsMargins(0, 0, 0, 0)
        self._apply_theme()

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

    def _clear_layout(self):
        while self._main_layout.count():
            item = self._main_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_sub_layout(item.layout())

    def _clear_sub_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_sub_layout(item.layout())

    def show_success(self, output_path: str):
        c = self._theme.colors
        self._output_path = output_path
        self._clear_layout()

        self.setStyleSheet(f"""
            QFrame#{self.__class__.__name__} {{
                background-color: {c["accent_success_bg"]};
                border: 1px solid {c["accent_success"]};
                border-radius: 12px;
            }}
        """)

        self._main_layout.setContentsMargins(16, 16, 16, 16)
        self._main_layout.setSpacing(8)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)

        icon = QLabel("\u2705")
        icon.setStyleSheet("font-size: 22px;")
        icon.setFixedWidth(30)
        row.addWidget(icon)

        info_layout = QVBoxLayout()
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(2)

        title = QLabel("处理完成！")
        title.setStyleSheet(f"color: {c['text_primary']}; font-size: 15px; font-weight: bold;")
        info_layout.addWidget(title)

        filename = os.path.basename(output_path)
        file_label = QLabel(filename)
        file_label.setStyleSheet(f"color: {c['text_secondary']}; font-size: 12px;")
        info_layout.addWidget(file_label)

        row.addLayout(info_layout)
        row.addStretch()
        self._main_layout.addLayout(row)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(8)

        open_btn = _btn("\U0001f4c2 打开文件")
        open_btn.setStyleSheet(
            f"background-color: {c['accent_success']}; color: {c['text_inverse']}; "
            f"border: none; border-radius: 8px; font-size: 13px; padding: 6px 14px;"
        )
        open_btn.clicked.connect(self._open_file)
        btn_row.addWidget(open_btn)

        copy_btn = _btn("\U0001f4cb 复制路径")
        copy_btn.setStyleSheet(
            f"background-color: {c['bg_tertiary']}; color: {c['text_secondary']}; "
            f"border: none; border-radius: 8px; font-size: 13px; padding: 6px 14px;"
        )
        copy_btn.clicked.connect(self._copy_path)
        btn_row.addWidget(copy_btn)

        btn_row.addStretch()
        self._main_layout.addLayout(btn_row)

    def show_error(self, error_msg: str):
        c = self._theme.colors
        self._output_path = None
        self._clear_layout()

        self.setStyleSheet(f"""
            QFrame#{self.__class__.__name__} {{
                background-color: {c["accent_danger_bg"]};
                border: 1px solid {c["accent_danger"]};
                border-radius: 12px;
            }}
        """)

        self._main_layout.setContentsMargins(16, 16, 16, 16)
        self._main_layout.setSpacing(4)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)

        icon = QLabel("\u274c")
        icon.setStyleSheet("font-size: 22px;")
        icon.setFixedWidth(30)
        row.addWidget(icon)

        info_layout = QVBoxLayout()
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(2)

        title = QLabel("处理失败")
        title.setStyleSheet(f"color: {c['text_primary']}; font-size: 15px; font-weight: bold;")
        info_layout.addWidget(title)

        msg_label = QLabel(error_msg)
        msg_label.setWordWrap(True)
        msg_label.setStyleSheet(f"color: {c['text_secondary']}; font-size: 12px;")
        info_layout.addWidget(msg_label)

        row.addLayout(info_layout)
        row.addStretch()
        self._main_layout.addLayout(row)

    def hide_panel(self):
        c = self._theme.colors
        self._clear_layout()
        self._main_layout.setContentsMargins(0, 0, 0, 0)
        self._apply_theme()

    def _open_file(self):
        if self._output_path:
            os.startfile(self._output_path)

    def _copy_path(self):
        if self._output_path:
            from PyQt5.QtWidgets import QApplication
            QApplication.clipboard().setText(self._output_path)
