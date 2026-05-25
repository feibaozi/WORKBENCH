import os
from PyQt5.QtWidgets import (QFrame, QLabel, QVBoxLayout, QHBoxLayout,
                                QPushButton, QFileDialog, QScrollArea, QWidget,
                                QSizePolicy)
from PyQt5.QtCore import Qt, QTimer

from ..components.inputs import DragDropZone, ModeSelector, FileCard
from ..components.panels import ProgressPanel, ResultPanel
from ..components.toast import Toast


class PageState:
    IDLE = "idle"
    PROCESSING = "processing"
    DONE = "done"
    ERROR = "error"


class MainPage(QFrame):
    def __init__(self, theme_manager, engine, config_manager,
                 on_theme_toggle=None, parent=None):
        super().__init__(parent)
        self._theme = theme_manager
        self._engine = engine
        self._config = config_manager
        self._on_theme_toggle = on_theme_toggle
        self._state = PageState.IDLE
        self._data_file = None
        self._keywords_file = None
        self._output_dir = ""
        self._current_mode = "daily"

        self._build()
        self._load_saved_state()

        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(150)
        self._poll_timer.timeout.connect(self._poll_progress)

    def _build(self):
        c = self._theme.colors
        self.setStyleSheet(f"background-color: {c['bg_primary']};")

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self._build_title_bar(main_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(
            f"QScrollArea {{ background-color: {c['bg_primary']}; border: none; }}"
        )
        main_layout.addWidget(scroll, 1)

        scroll_content = QWidget()
        scroll_content.setStyleSheet(f"background-color: {c['bg_primary']};")
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(22, 12, 22, 22)
        scroll_layout.setSpacing(12)
        scroll.setWidget(scroll_content)

        self._build_mode_selector(scroll_layout)
        self._build_data_file(scroll_layout)
        self._build_keywords(scroll_layout)
        self._build_output(scroll_layout)
        self._build_action(scroll_layout)
        self._build_progress(scroll_layout)
        self._build_result(scroll_layout)

        scroll_layout.addStretch()

        self._toast = Toast(self)
        self._toast.raise_()

    def _build_title_bar(self, parent_layout):
        c = self._theme.colors
        bar = QFrame()
        bar.setFixedHeight(48)
        bar.setStyleSheet(f"background-color: {c['bg_secondary']}; border: none;")

        bar_layout = QHBoxLayout(bar)
        bar_layout.setContentsMargins(20, 0, 14, 0)

        title = QLabel("\U0001f4ca  销售数据处理工具")
        title.setStyleSheet(f"color: {c['text_primary']}; font-size: 16px; font-weight: bold;")
        bar_layout.addWidget(title)

        bar_layout.addStretch()

        self._status_label = QLabel("")
        self._status_label.setStyleSheet(f"color: {c['text_tertiary']}; font-size: 12px;")
        bar_layout.addWidget(self._status_label)

        self._status_label2 = QLabel("")
        self._status_label2.setStyleSheet(f"color: {c['text_tertiary']}; font-size: 12px;")
        bar_layout.addWidget(self._status_label2)

        theme_icon = "\u2600" if self._theme.is_dark else "\U0001f319"
        self._theme_btn = QPushButton(f"{theme_icon}  {self._theme.display_name}")
        self._theme_btn.setFixedSize(120, 30)
        self._theme_btn.setCursor(Qt.PointingHandCursor)
        self._theme_btn.setStyleSheet(
            f"background-color: {c['bg_tertiary']}; color: {c['text_secondary']}; "
            f"border: none; border-radius: 8px; font-size: 12px;"
        )
        self._theme_btn.clicked.connect(self._toggle_theme)
        bar_layout.addWidget(self._theme_btn)

        parent_layout.addWidget(bar)

    def _build_mode_selector(self, layout):
        c = self._theme.colors
        container = QFrame()
        container.setStyleSheet(
            f"background-color: {c['bg_secondary']}; border: 1px solid {c['border']}; "
            f"border-radius: 16px;"
        )

        inner = QVBoxLayout(container)
        inner.setContentsMargins(16, 16, 16, 16)

        self._mode_selector = ModeSelector(self._theme)
        self._mode_selector.mode_changed.connect(self._on_mode_changed)
        inner.addWidget(self._mode_selector)

        layout.addWidget(container)

    def _build_data_file(self, layout):
        c = self._theme.colors
        container = QFrame()
        container.setStyleSheet(
            f"background-color: {c['bg_secondary']}; border: 1px solid {c['border']}; "
            f"border-radius: 16px;"
        )

        inner = QVBoxLayout(container)
        inner.setContentsMargins(16, 14, 16, 14)
        inner.setSpacing(8)

        header = QLabel("\U0001f4e5  数据文件")
        header.setStyleSheet(f"color: {c['text_primary']}; font-size: 14px; font-weight: bold;")
        inner.addWidget(header)

        self._drop_zone = DragDropZone(self._theme)
        self._drop_zone.file_dropped.connect(self._on_data_file_selected)
        inner.addWidget(self._drop_zone)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(8)

        browse_btn = QPushButton("\U0001f4c2 浏览选择")
        browse_btn.setFixedSize(100, 30)
        browse_btn.setCursor(Qt.PointingHandCursor)
        browse_btn.setStyleSheet(
            f"background-color: {c['bg_tertiary']}; color: {c['text_secondary']}; "
            f"border: none; border-radius: 8px; font-size: 12px;"
        )
        browse_btn.clicked.connect(self._browse_data_file)
        btn_row.addWidget(browse_btn)

        self._remove_data_btn = QPushButton("\u2715 移除")
        self._remove_data_btn.setFixedSize(80, 30)
        self._remove_data_btn.setCursor(Qt.PointingHandCursor)
        self._remove_data_btn.setStyleSheet(
            f"background-color: {c['accent_danger_bg']}; color: {c['accent_danger']}; "
            f"border: none; border-radius: 8px; font-size: 12px;"
        )
        self._remove_data_btn.clicked.connect(self._clear_data_file)
        self._remove_data_btn.hide()
        btn_row.addWidget(self._remove_data_btn)

        btn_row.addStretch()
        inner.addLayout(btn_row)

        layout.addWidget(container)

    def _build_keywords(self, layout):
        self._keywords_card = FileCard(
            self._theme,
            label_text="\U0001f3f7 关键字配置文件"
        )
        self._keywords_card.file_cleared.connect(self._on_keywords_cleared)
        layout.addWidget(self._keywords_card)

    def _build_output(self, layout):
        c = self._theme.colors
        container = QFrame()
        container.setStyleSheet(
            f"background-color: {c['bg_secondary']}; border: 1px solid {c['border']}; "
            f"border-radius: 16px;"
        )

        inner = QVBoxLayout(container)
        inner.setContentsMargins(16, 14, 16, 14)
        inner.setSpacing(8)

        header = QLabel("\U0001f4c1  输出目录")
        header.setStyleSheet(f"color: {c['text_primary']}; font-size: 14px; font-weight: bold;")
        inner.addWidget(header)

        path_frame = QFrame()
        path_frame.setStyleSheet(
            f"background-color: {c['bg_tertiary']}; border: none; border-radius: 10px;"
        )
        path_frame.setFixedHeight(38)
        path_layout = QHBoxLayout(path_frame)
        path_layout.setContentsMargins(12, 0, 12, 0)

        self._output_path_label = QLabel("未设置输出目录")
        self._output_path_label.setStyleSheet(f"color: {c['text_tertiary']}; font-size: 12px;")
        path_layout.addWidget(self._output_path_label)
        inner.addWidget(path_frame)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 0, 0, 0)
        btn_row.setSpacing(8)

        change_btn = QPushButton("\U0001f4c1 更改目录")
        change_btn.setFixedSize(100, 30)
        change_btn.setCursor(Qt.PointingHandCursor)
        change_btn.clicked.connect(self._browse_output_dir)
        btn_row.addWidget(change_btn)

        open_btn = QPushButton("\U0001f4c2 打开目录")
        open_btn.setFixedSize(100, 30)
        open_btn.setCursor(Qt.PointingHandCursor)
        open_btn.clicked.connect(self._open_output_dir)
        btn_row.addWidget(open_btn)

        btn_row.addStretch()
        inner.addLayout(btn_row)

        layout.addWidget(container)

    def _build_action(self, layout):
        c = self._theme.colors
        self._action_btn = QPushButton("\u25b6  开始处理")
        self._action_btn.setFixedHeight(50)
        self._action_btn.setCursor(Qt.PointingHandCursor)
        self._action_btn.setStyleSheet(
            f"background-color: {c['accent_primary']}; color: {c['text_inverse']}; "
            f"border: none; border-radius: 12px; font-size: 16px; font-weight: bold;"
        )
        self._action_btn.clicked.connect(self._start_processing)
        layout.addWidget(self._action_btn)

    def _build_progress(self, layout):
        self._progress_panel = ProgressPanel(self._theme)
        layout.addWidget(self._progress_panel)

    def _build_result(self, layout):
        self._result_panel = ResultPanel(self._theme)
        layout.addWidget(self._result_panel)

    def _load_saved_state(self):
        saved_mode = self._config.last_mode
        self._on_mode_changed(saved_mode)
        self._mode_selector.set_mode(saved_mode)

        saved_output = self._config.output_dir
        if saved_output and os.path.isdir(saved_output):
            self._output_dir = saved_output
            c = self._theme.colors
            self._output_path_label.setText(saved_output)
            self._output_path_label.setStyleSheet(f"color: {c['text_secondary']}; font-size: 12px;")

        saved_keywords = self._config.keywords_path
        if saved_keywords and os.path.isfile(saved_keywords):
            self._keywords_card.set_file(saved_keywords)
            self._keywords_file = saved_keywords

    def _browse_data_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择销售数据文件", "",
            "Excel文件 (*.xlsx);;所有文件 (*.*)"
        )
        if path:
            self._drop_zone.set_file(path)

    def _on_data_file_selected(self, path):
        self._data_file = path
        self._remove_data_btn.show()

    def _clear_data_file(self):
        self._data_file = None
        self._drop_zone.clear()
        self._remove_data_btn.hide()

    def _on_mode_changed(self, mode: str):
        self._current_mode = mode
        self._config.last_mode = mode
        mode_name = "日度打款" if mode == "daily" else "周度认申赎"
        c = self._theme.colors
        self._status_label.setText(f"模式: {mode_name}")
        self._status_label.setStyleSheet(f"color: {c['text_tertiary']}; font-size: 12px;")

    def _on_keywords_cleared(self):
        self._keywords_file = None

    def _browse_output_dir(self):
        path = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if path:
            self._output_dir = path
            c = self._theme.colors
            self._output_path_label.setText(path)
            self._output_path_label.setStyleSheet(f"color: {c['text_secondary']}; font-size: 12px;")
            self._config.output_dir = path

    def _open_output_dir(self):
        if self._output_dir and os.path.isdir(self._output_dir):
            os.startfile(self._output_dir)
        elif self._output_dir:
            self._toast.show_message("\u26a0 输出目录不存在", bg_color="#F59E0B")
        else:
            self._toast.show_message("\u26a0 请先设置输出目录", bg_color="#F59E0B")

    def _toggle_theme(self):
        self._theme.toggle()
        if self._on_theme_toggle:
            self._on_theme_toggle()

    def _start_processing(self):
        if self._state == PageState.PROCESSING:
            self._engine.cancel()
            self._set_state(PageState.IDLE)
            self._poll_timer.stop()
            self._toast.show_message("\u23f9 已取消处理", bg_color="#64748B")
            return

        self._data_file = self._drop_zone.file_path
        self._keywords_file = self._keywords_card.file_path

        if not self._data_file or not os.path.isfile(self._data_file):
            self._toast.show_message("\u26a0 请先选择数据文件", bg_color="#F59E0B")
            return

        if not self._keywords_file or not os.path.isfile(self._keywords_file):
            self._toast.show_message("\u26a0 请先选择关键字配置文件", bg_color="#F59E0B")
            return

        if not self._output_dir:
            desktop = os.path.join(os.path.expanduser("~"), "Desktop")
            self._output_dir = desktop
            c = self._theme.colors
            self._output_path_label.setText(desktop)
            self._output_path_label.setStyleSheet(f"color: {c['text_secondary']}; font-size: 12px;")
            self._config.output_dir = desktop

        self._config.keywords_path = self._keywords_card.file_path

        self._set_state(PageState.PROCESSING)
        self._result_panel.hide_panel()
        self._progress_panel.reset()

        self._engine.start_processing(
            self._data_file,
            self._keywords_file,
            self._output_dir,
            self._current_mode
        )
        self._poll_timer.start()

    def _poll_progress(self):
        q = self._engine.get_progress_queue()
        try:
            while True:
                msg = q.get_nowait()
                step = msg.get("step", "")
                text = msg.get("msg", "")
                progress = msg.get("progress", 0)

                if step == "done":
                    self._progress_panel.update_progress(progress, text)
                    self._set_state(PageState.DONE)
                    self._poll_timer.stop()
                    self._toast.show_message("\u2705 处理完成！", bg_color="#10B981")
                    return
                elif step == "done_path":
                    self._result_panel.show_success(text)
                    return
                elif step == "error":
                    self._progress_panel.set_status(text)
                    self._result_panel.show_error(text)
                    self._set_state(PageState.ERROR)
                    self._poll_timer.stop()
                    self._toast.show_message("\u274c 处理失败", bg_color="#EF4444")
                    return
                elif step == "cancelled":
                    self._progress_panel.set_status(text)
                    self._poll_timer.stop()
                    return
                else:
                    self._progress_panel.update_progress(progress, text)
        except Exception:
            pass

    def _set_state(self, state: str):
        self._state = state
        c = self._theme.colors
        if state == PageState.PROCESSING:
            self._action_btn.setText("\u23f9  取消处理")
            self._action_btn.setStyleSheet(
                f"background-color: {c['accent_danger']}; color: {c['text_inverse']}; "
                f"border: none; border-radius: 12px; font-size: 16px; font-weight: bold;"
            )
        else:
            self._action_btn.setText("\u25b6  开始处理")
            self._action_btn.setStyleSheet(
                f"background-color: {c['accent_primary']}; color: {c['text_inverse']}; "
                f"border: none; border-radius: 12px; font-size: 16px; font-weight: bold;"
            )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, '_toast') and self._toast:
            pw = self.width()
            self._toast.move((pw - self._toast.width()) // 2,
                             self.height() - 70)
