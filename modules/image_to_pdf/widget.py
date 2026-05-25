import os
from datetime import datetime

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QProgressBar, QMessageBox, QGroupBox, QFormLayout,
    QComboBox, QDoubleSpinBox, QSplitter, QFrame,
)
from PyQt5.QtCore import Qt
from .converter import ImageToPdfConverter, ImageListWidget


class ImageToPdfWidget(QWidget):
    """图片转PDF工具"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.converter_thread = None
        self.output_path = ""
        self._init_ui()

    def _init_ui(self):
        main_layout = QHBoxLayout(self)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)

        drop_area = QFrame()
        drop_area.setFrameStyle(QFrame.Sunken | QFrame.StyledPanel)
        drop_area.setAcceptDrops(True)
        drop_area.setStyleSheet("""
            QFrame {
                border: 2px dashed #ccc;
                border-radius: 10px;
                background: #fafafa;
                min-height: 100px;
            }
            QFrame:hover {
                border-color: #4a90d9;
                background: #f0f7ff;
            }
        """)

        drop_layout = QVBoxLayout(drop_area)
        drop_label = QLabel("拖放图片文件到此处\n或点击下方按钮选择")
        drop_label.setAlignment(Qt.AlignCenter)
        drop_label.setStyleSheet("font-size: 14px; color: #666;")
        drop_layout.addWidget(drop_label)

        drop_area.dragEnterEvent = self._on_drop_enter
        drop_area.dropLeaveEvent = self._on_drop_leave
        drop_area.dropEvent = self._on_drop

        left_layout.addWidget(drop_area)

        button_layout = QHBoxLayout()

        self.add_button = QPushButton("添加图片")
        self.add_button.clicked.connect(self.add_images)
        button_layout.addWidget(self.add_button)

        self.remove_button = QPushButton("删除选中")
        self.remove_button.clicked.connect(self.remove_selected)
        button_layout.addWidget(self.remove_button)

        self.clear_button = QPushButton("清空列表")
        self.clear_button.clicked.connect(self.clear_list)
        button_layout.addWidget(self.clear_button)

        left_layout.addLayout(button_layout)

        self.image_list = ImageListWidget()
        self.image_list.setMinimumHeight(200)
        left_layout.addWidget(self.image_list)

        sort_layout = QHBoxLayout()
        sort_label = QLabel("排序方式:")
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["添加顺序", "名称", "大小"])
        self.sort_combo.currentIndexChanged.connect(self.sort_list)
        sort_layout.addWidget(sort_label)
        sort_layout.addWidget(self.sort_combo)
        left_layout.addLayout(sort_layout)

        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        settings_group = QGroupBox("转换设置")
        settings_layout = QFormLayout(settings_group)

        self.page_size_combo = QComboBox()
        self.page_size_combo.addItems(["A4", "Letter", "Legal"])
        settings_layout.addRow("页面大小:", self.page_size_combo)

        self.orientation_combo = QComboBox()
        self.orientation_combo.addItems(["Portrait", "Landscape"])
        settings_layout.addRow("页面方向:", self.orientation_combo)

        self.margin_spin = QDoubleSpinBox()
        self.margin_spin.setRange(0, 50)
        self.margin_spin.setValue(10)
        self.margin_spin.setSuffix(" mm")
        settings_layout.addRow("边距:", self.margin_spin)

        self.scale_combo = QComboBox()
        self.scale_combo.addItems(["Fit", "Fill"])
        settings_layout.addRow("缩放模式:", self.scale_combo)

        right_layout.addWidget(settings_group)

        output_group = QGroupBox("输出设置")
        output_layout = QVBoxLayout(output_group)

        self.output_path_label = QLabel("输出路径: 未选择")
        self.output_path_label.setWordWrap(True)
        output_layout.addWidget(self.output_path_label)

        self.browse_button = QPushButton("选择输出位置")
        self.browse_button.clicked.connect(self.select_output_path)
        output_layout.addWidget(self.browse_button)

        right_layout.addWidget(output_group)

        progress_group = QGroupBox("转换进度")
        progress_layout = QVBoxLayout(progress_group)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        progress_layout.addWidget(self.progress_bar)

        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("color: #666;")
        progress_layout.addWidget(self.status_label)

        right_layout.addWidget(progress_group)

        self.convert_button = QPushButton("开始转换")
        self.convert_button.clicked.connect(self.start_conversion)
        self.convert_button.setStyleSheet("""
            QPushButton {
                background: #4a90d9;
                color: white;
                border: none;
                padding: 10px;
                border-radius: 5px;
                font-size: 14px;
            }
            QPushButton:hover {
                background: #3a7bc8;
            }
            QPushButton:disabled {
                background: #ccc;
            }
        """)
        right_layout.addWidget(self.convert_button)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([500, 350])

        main_layout.addWidget(splitter)

    def _on_drop_enter(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def _on_drop_leave(self, event):
        event.accept()

    def _on_drop(self, event):
        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            for url in event.mimeData().urls():
                if url.isLocalFile():
                    path = url.toLocalFile()
                    if os.path.isfile(path) and self.image_list.is_valid_image(path):
                        if not self.image_list.contains_file(path):
                            self.image_list.add_image_item(path)

    def add_images(self):
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "选择图片文件",
            "",
            "图片文件 (*.jpg *.jpeg *.png *.bmp *.gif *.tiff *.webp)"
        )
        for file in files:
            if not self.image_list.contains_file(file):
                self.image_list.add_image_item(file)

    def remove_selected(self):
        selected_items = self.image_list.selectedItems()
        for item in selected_items:
            self.image_list.takeItem(self.image_list.row(item))

    def clear_list(self):
        self.image_list.clear()

    def sort_list(self):
        sort_by = self.sort_combo.currentText()
        files = self.image_list.get_all_files()
        if sort_by == "名称":
            files.sort(key=lambda x: os.path.basename(x).lower())
        elif sort_by == "大小":
            files.sort(key=lambda x: os.path.getsize(x))
        self.image_list.clear()
        for file in files:
            self.image_list.add_image_item(file)

    def select_output_path(self):
        path, _ = QFileDialog.getSaveFileName(
            self,
            "选择输出PDF文件",
            f"output_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
            "PDF文件 (*.pdf)"
        )
        if path:
            self.output_path = path
            self.output_path_label.setText(f"输出路径: {path}")

    def start_conversion(self):
        files = self.image_list.get_all_files()
        if not files:
            QMessageBox.warning(self, "警告", "请先添加图片文件")
            return
        if not self.output_path:
            default_path = f"output_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            self.output_path = os.path.join(os.getcwd(), default_path)
            self.output_path_label.setText(f"输出路径: {self.output_path}")

        self.convert_button.setEnabled(False)
        self.progress_bar.setValue(0)
        self.status_label.setText("准备转换...")

        self.converter_thread = ImageToPdfConverter(
            files, self.output_path,
            self.page_size_combo.currentText(),
            self.orientation_combo.currentText(),
            self.margin_spin.value(),
            self.scale_combo.currentText(),
        )
        self.converter_thread.progress_updated.connect(self.update_progress)
        self.converter_thread.conversion_finished.connect(self._on_conversion_finished)
        self.converter_thread.start()

    def update_progress(self, progress, message):
        self.progress_bar.setValue(progress)
        self.status_label.setText(message)

    def _on_conversion_finished(self, success, message):
        self.convert_button.setEnabled(True)
        if success:
            self.status_label.setText("转换完成")
            QMessageBox.information(self, "成功", message)
            reply = QMessageBox.question(
                self, "提示", "是否打开输出目录？",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                os.startfile(os.path.dirname(self.output_path))
        else:
            self.status_label.setText("转换失败")
            QMessageBox.critical(self, "错误", message)
