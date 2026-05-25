from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QProgressBar,
    QFileDialog, QCheckBox, QListWidget, QListWidgetItem,
    QTextEdit
)
from PyQt5.QtCore import QThread, pyqtSignal
from ..core.pdf_merger import merge_pdfs, merge_pdfs_from_folder


class MergeThread(QThread):
    result_ready = pyqtSignal(dict)

    def __init__(self, input_files, output_path, from_folder=False):
        super().__init__()
        self.input_files = input_files
        self.output_path = output_path
        self.from_folder = from_folder

    def run(self):
        if self.from_folder:
            result = merge_pdfs_from_folder(self.input_files, self.output_path)
        else:
            result = merge_pdfs(self.input_files, self.output_path)
        self.result_ready.emit(result)


class MergeTab(QWidget):
    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        self.selected_files = []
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

        self.chk_batch = QCheckBox('从文件夹批量合并')
        self.chk_batch.stateChanged.connect(self.toggle_batch_mode)
        layout.addWidget(self.chk_batch)

        self.file_list = QListWidget()
        self.file_list.setVisible(False)
        self.file_list.setMaximumHeight(120)
        layout.addWidget(self.file_list)

        btn_layout = QHBoxLayout()
        self.btn_add_files = QPushButton('添加文件')
        self.btn_add_files.clicked.connect(self.add_files)
        btn_layout.addWidget(self.btn_add_files)
        self.btn_remove_file = QPushButton('移除选中')
        self.btn_remove_file.clicked.connect(self.remove_file)
        btn_layout.addWidget(self.btn_remove_file)
        self.btn_clear_files = QPushButton('清空列表')
        self.btn_clear_files.clicked.connect(self.clear_files)
        btn_layout.addWidget(self.btn_clear_files)
        layout.addLayout(btn_layout)

        output_layout = QHBoxLayout()
        output_layout.addWidget(QLabel('输出文件:'))
        self.output_path = QLineEdit()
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
        self.result_text.setMaximumHeight(100)
        layout.addWidget(self.result_text)

        self.btn_merge = QPushButton('开始合并')
        self.btn_merge.clicked.connect(self.start_merge)
        layout.addWidget(self.btn_merge)

        self.setLayout(layout)

    def toggle_batch_mode(self, state):
        self.file_list.setVisible(not state)
        self.btn_add_files.setVisible(not state)
        self.btn_remove_file.setVisible(not state)
        self.btn_clear_files.setVisible(not state)
        self.btn_select_input.setText('选择文件夹' if state else '选择文件')

    def select_input(self):
        if self.chk_batch.isChecked():
            path = QFileDialog.getExistingDirectory(self, '选择输入文件夹')
            if path:
                self.input_path.setText(path)
        else:
            paths, _ = QFileDialog.getOpenFileNames(self, '选择PDF文件', '', 'PDF Files (*.pdf)')
            if paths:
                self.input_path.setText('已选择 {} 个文件'.format(len(paths)))
                for path in paths:
                    if path not in self.selected_files:
                        self.selected_files.append(path)
                        self.file_list.addItem(QListWidgetItem(path))

    def add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, '添加PDF文件', '', 'PDF Files (*.pdf)')
        if paths:
            for path in paths:
                if path not in self.selected_files:
                    self.selected_files.append(path)
                    self.file_list.addItem(QListWidgetItem(path))
            self.input_path.setText('已选择 {} 个文件'.format(len(self.selected_files)))

    def remove_file(self):
        selected_items = self.file_list.selectedItems()
        for item in selected_items:
            path = item.text()
            if path in self.selected_files:
                self.selected_files.remove(path)
            self.file_list.takeItem(self.file_list.row(item))
        self.input_path.setText('已选择 {} 个文件'.format(len(self.selected_files)))

    def clear_files(self):
        self.selected_files.clear()
        self.file_list.clear()
        self.input_path.clear()

    def select_output(self):
        path, _ = QFileDialog.getSaveFileName(self, '保存合并文件', '', 'PDF Files (*.pdf)')
        if path:
            if not path.lower().endswith('.pdf'):
                path += '.pdf'
            self.output_path.setText(path)

    def start_merge(self):
        output_path = self.output_path.text().strip()

        if not output_path:
            self.parent.show_error('请选择输出文件')
            return

        if self.chk_batch.isChecked():
            input_path = self.input_path.text().strip()
            if not input_path:
                self.parent.show_error('请选择输入文件夹')
                return
            input_data = input_path
            from_folder = True
        else:
            if not self.selected_files:
                self.parent.show_error('请选择要合并的PDF文件')
                return
            input_data = self.selected_files
            from_folder = False

        self.btn_merge.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(50)
        self.result_text.clear()

        self.thread = MergeThread(input_data, output_path, from_folder)
        self.thread.result_ready.connect(self.handle_result)
        self.thread.start()

    def handle_result(self, result):
        self.progress_bar.setVisible(False)
        self.btn_merge.setEnabled(True)

        if result['success']:
            self.parent.show_success(f"合并成功，共合并 {result.get('merged_count', 0)} 个文件")
            self.result_text.setText(f"输出文件: {self.output_path.text()}\n合并文件数: {result.get('merged_count', 0)}")
        else:
            self.parent.show_error(result['message'])
            self.result_text.setText(f"错误: {result['message']}")
