from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QComboBox, QLineEdit, QProgressBar,
    QFileDialog, QCheckBox, QTextEdit
)
from PyQt5.QtCore import QThread, pyqtSignal
from ..core.pdf_compressor import compress_pdf
import os


class CompressThread(QThread):
    progress_update = pyqtSignal(int)
    result_ready = pyqtSignal(dict)

    def __init__(self, input_paths, output_folder, quality):
        super().__init__()
        self.input_paths = input_paths
        self.output_folder = output_folder
        self.quality = quality

    def run(self):
        results = []
        total = len(self.input_paths)

        for i, input_path in enumerate(self.input_paths):
            filename = os.path.basename(input_path)
            output_path = os.path.join(self.output_folder, f"compressed_{filename}")
            result = compress_pdf(input_path, output_path, self.quality)
            result['filename'] = filename
            results.append(result)
            self.progress_update.emit(int((i + 1) / total * 100))

        self.result_ready.emit({
            'success': sum(1 for r in results if r['success']) > 0,
            'results': results
        })


class CompressTab(QWidget):
    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        input_layout = QHBoxLayout()
        input_layout.addWidget(QLabel('输入:'))
        self.input_path = QLineEdit()
        self.input_path.setReadOnly(True)
        input_layout.addWidget(self.input_path)
        self.btn_select_input = QPushButton('选择文件/文件夹')
        self.btn_select_input.clicked.connect(self.select_input)
        input_layout.addWidget(self.btn_select_input)
        layout.addLayout(input_layout)

        self.chk_batch = QCheckBox('批量处理文件夹')
        self.chk_batch.stateChanged.connect(self.toggle_batch_mode)
        layout.addWidget(self.chk_batch)

        output_layout = QHBoxLayout()
        output_layout.addWidget(QLabel('输出文件夹:'))
        self.output_path = QLineEdit()
        self.output_path.setReadOnly(True)
        output_layout.addWidget(self.output_path)
        self.btn_select_output = QPushButton('选择')
        self.btn_select_output.clicked.connect(self.select_output)
        output_layout.addWidget(self.btn_select_output)
        layout.addLayout(output_layout)

        quality_layout = QHBoxLayout()
        quality_layout.addWidget(QLabel('压缩质量:'))
        self.cb_quality = QComboBox()
        self.cb_quality.addItems([
            'screen - 最低质量，最大压缩率',
            'ebook - 中等质量，适合阅读',
            'printer - 高质量，适合打印',
            'prepress - 最高质量，最小压缩率'
        ])
        self.cb_quality.setCurrentIndex(1)
        quality_layout.addWidget(self.cb_quality)
        layout.addLayout(quality_layout)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setMaximumHeight(150)
        layout.addWidget(self.result_text)

        self.btn_compress = QPushButton('开始压缩')
        self.btn_compress.clicked.connect(self.start_compress)
        layout.addWidget(self.btn_compress)

        self.setLayout(layout)

    def toggle_batch_mode(self, state):
        self.btn_select_input.setText('选择文件夹' if state else '选择文件')

    def select_input(self):
        if self.chk_batch.isChecked():
            path = QFileDialog.getExistingDirectory(self, '选择输入文件夹')
            if path:
                self.input_path.setText(path)
        else:
            path, _ = QFileDialog.getOpenFileName(self, '选择PDF文件', '', 'PDF Files (*.pdf)')
            if path:
                self.input_path.setText(path)

    def select_output(self):
        path = QFileDialog.getExistingDirectory(self, '选择输出文件夹')
        if path:
            self.output_path.setText(path)

    def get_quality(self):
        text = self.cb_quality.currentText()
        return text.split(' ')[0]

    def start_compress(self):
        input_path = self.input_path.text().strip()
        output_folder = self.output_path.text().strip()

        if not input_path:
            self.parent.show_error('请选择输入文件或文件夹')
            return

        if not output_folder:
            self.parent.show_error('请选择输出文件夹')
            return

        self.btn_compress.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.result_text.clear()

        if self.chk_batch.isChecked():
            pdf_files = [os.path.join(input_path, f) for f in os.listdir(input_path) if f.lower().endswith('.pdf')]
            if not pdf_files:
                self.parent.show_error('输入文件夹中没有PDF文件')
                self.btn_compress.setEnabled(True)
                self.progress_bar.setVisible(False)
                return
        else:
            pdf_files = [input_path]

        self.thread = CompressThread(pdf_files, output_folder, self.get_quality())
        self.thread.progress_update.connect(self.update_progress)
        self.thread.result_ready.connect(self.handle_result)
        self.thread.start()

    def update_progress(self, value):
        self.progress_bar.setValue(value)

    def handle_result(self, result):
        self.progress_bar.setVisible(False)
        self.btn_compress.setEnabled(True)

        if result['success']:
            self.parent.show_success('压缩完成')

        text = ''
        for r in result['results']:
            if r['success']:
                text += f"✓ {r['filename']}\n"
                text += f"  原始: {r['original_size']} MB → 压缩后: {r['compressed_size']} MB ({r['reduction']}% 节省)\n\n"
            else:
                text += f"✗ {r['filename']}\n  错误: {r['message']}\n\n"

        self.result_text.setText(text)
