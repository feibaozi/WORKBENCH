from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QProgressBar,
    QFileDialog, QCheckBox, QTextEdit
)
from PyQt5.QtCore import QThread, pyqtSignal
from ..core.pdf_splitter import split_pdf
import os


class SplitThread(QThread):
    progress_update = pyqtSignal(int)
    result_ready = pyqtSignal(dict)

    def __init__(self, input_paths, output_folder, page_spec):
        super().__init__()
        self.input_paths = input_paths
        self.output_folder = output_folder
        self.page_spec = page_spec

    def run(self):
        results = []
        total = len(self.input_paths)

        for i, input_path in enumerate(self.input_paths):
            filename = os.path.basename(input_path)
            base_name = os.path.splitext(filename)[0]
            output_filename = f"{base_name}_pages_{self.page_spec.replace(',', '_').replace('-', 'to')}.pdf"
            output_path = os.path.join(self.output_folder, output_filename)

            result = split_pdf(input_path, output_path, self.page_spec)
            result['filename'] = filename
            results.append(result)
            self.progress_update.emit(int((i + 1) / total * 100))

        self.result_ready.emit({
            'success': sum(1 for r in results if r['success']) > 0,
            'results': results
        })


class SplitTab(QWidget):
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
        layout.addWidget(self.chk_batch)

        page_layout = QHBoxLayout()
        page_layout.addWidget(QLabel('页码范围:'))
        self.page_spec = QLineEdit()
        self.page_spec.setPlaceholderText('例如: 1-10,20,25-30')
        page_layout.addWidget(self.page_spec)
        layout.addLayout(page_layout)

        hint_label = QLabel('提示: 使用连字符表示范围(如1-10)，逗号分隔多个范围或页码')
        hint_label.setStyleSheet('color: gray; font-size: 12px;')
        layout.addWidget(hint_label)

        output_layout = QHBoxLayout()
        output_layout.addWidget(QLabel('输出文件夹:'))
        self.output_path = QLineEdit()
        self.output_path.setReadOnly(True)
        output_layout.addWidget(self.output_path)
        self.btn_select_output = QPushButton('选择')
        self.btn_select_output.clicked.connect(self.select_output)
        output_layout.addWidget(self.btn_select_output)
        layout.addLayout(output_layout)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setMaximumHeight(150)
        layout.addWidget(self.result_text)

        self.btn_split = QPushButton('开始拆分')
        self.btn_split.clicked.connect(self.start_split)
        layout.addWidget(self.btn_split)

        self.setLayout(layout)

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

    def start_split(self):
        input_path = self.input_path.text().strip()
        output_folder = self.output_path.text().strip()
        page_spec = self.page_spec.text().strip()

        if not input_path:
            self.parent.show_error('请选择输入文件或文件夹')
            return

        if not page_spec:
            self.parent.show_error('请输入页码范围')
            return

        if not output_folder:
            self.parent.show_error('请选择输出文件夹')
            return

        self.btn_split.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.result_text.clear()

        if self.chk_batch.isChecked():
            pdf_files = [os.path.join(input_path, f) for f in os.listdir(input_path) if f.lower().endswith('.pdf')]
            if not pdf_files:
                self.parent.show_error('输入文件夹中没有PDF文件')
                self.btn_split.setEnabled(True)
                self.progress_bar.setVisible(False)
                return
        else:
            pdf_files = [input_path]

        self.thread = SplitThread(pdf_files, output_folder, page_spec)
        self.thread.progress_update.connect(self.update_progress)
        self.thread.result_ready.connect(self.handle_result)
        self.thread.start()

    def update_progress(self, value):
        self.progress_bar.setValue(value)

    def handle_result(self, result):
        self.progress_bar.setVisible(False)
        self.btn_split.setEnabled(True)

        if result['success']:
            self.parent.show_success('拆分完成')

        text = ''
        for r in result['results']:
            if r['success']:
                text += f"✓ {r['filename']}\n"
                text += f"  提取页数: {r['extracted_pages']}/{r['total_pages']}\n\n"
            else:
                text += f"✗ {r['filename']}\n  错误: {r['message']}\n\n"

        self.result_text.setText(text)
