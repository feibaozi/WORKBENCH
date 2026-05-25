from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout,
                             QTabWidget, QLabel, QPushButton, QFileDialog, 
                             QTableWidget, QTableWidgetItem, QHeaderView,
                             QSplitter, QTextEdit, QProgressBar, QMessageBox,
                             QGroupBox, QLineEdit, QFormLayout, QComboBox,
                             QInputDialog, QDialog, QDialogButtonBox, QMenu, QCheckBox,
                             QRadioButton)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QKeySequence
from PyQt5.QtWidgets import QApplication
import sys
import os
import json
from ..core.data_manager import DataManager
from ..core.batch_processor import BatchProcessor
from ..core.template_library import TemplateLibrary
from ..core.header_template_manager import HeaderTemplateManager
from .template_library_dialog import TemplateLibraryDialog
from .header_template_dialog import HeaderTemplateDialog


class HeadersDialog(QDialog):
    def __init__(self, current_headers, parent=None):
        super().__init__(parent)
        self.setWindowTitle("设置列名")
        self.headers = current_headers.copy()
        
        layout = QVBoxLayout(self)
        
        form_layout = QFormLayout()
        self.header_edits = []
        
        for i, header in enumerate(self.headers):
            edit = QLineEdit(header)
            form_layout.addRow(f"列 {i+1}:", edit)
            self.header_edits.append(edit)
        
        add_btn_layout = QHBoxLayout()
        add_header_btn = QPushButton("添加列")
        add_header_btn.clicked.connect(self.add_header)
        add_btn_layout.addWidget(add_header_btn)
        add_btn_layout.addStretch()
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        
        layout.addLayout(form_layout)
        layout.addLayout(add_btn_layout)
        layout.addWidget(buttons)
    
    def add_header(self):
        edit = QLineEdit(f"列{len(self.header_edits)+1}")
        form_layout = self.layout().itemAt(0).layout()
        form_layout.addRow(f"列 {len(self.header_edits)+1}:", edit)
        self.header_edits.append(edit)
    
    def get_headers(self):
        return [edit.text().strip() for edit in self.header_edits]


class SyncPreviewDialog(QDialog):
    def __init__(self, preview_info, parent=None):
        super().__init__(parent)
        self.setWindowTitle("同步预览")
        self.preview = preview_info
        
        layout = QVBoxLayout(self)
        
        # 预览摘要
        summary_group = QGroupBox("同步摘要")
        summary_layout = QFormLayout(summary_group)
        
        strategy_text = {
            'overwrite': '完全覆盖',
            'merge': '智能合并',
            'append': '追加模式'
        }
        summary_layout.addRow("同步策略：", QLabel(strategy_text.get(preview_info['strategy'], preview_info['strategy'])))
        summary_layout.addRow("Excel 数据行数：", QLabel(str(preview_info['excel_row_count'])))
        summary_layout.addRow("内置数据行数：", QLabel(str(preview_info['builtin_row_count'])))
        
        if preview_info['new_rows'] > 0:
            new_label = QLabel(str(preview_info['new_rows']))
            new_label.setStyleSheet('color: green; font-weight: bold;')
            summary_layout.addRow("新增行数：", new_label)
        
        if preview_info['updated_rows'] > 0:
            update_label = QLabel(str(preview_info['updated_rows']))
            update_label.setStyleSheet('color: blue; font-weight: bold;')
            summary_layout.addRow("更新行数：", update_label)
        
        if preview_info['deleted_rows'] > 0:
            delete_label = QLabel(str(preview_info['deleted_rows']))
            delete_label.setStyleSheet('color: red; font-weight: bold;')
            summary_layout.addRow("删除行数：", delete_label)
        
        layout.addWidget(summary_group)
        
        # 按钮
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        ok_btn = buttons.button(QDialogButtonBox.Ok)
        ok_btn.setText("确认同步")
        ok_btn.clicked.connect(self.accept)
        cancel_btn = buttons.button(QDialogButtonBox.Cancel)
        cancel_btn.setText("取消")
        cancel_btn.clicked.connect(self.reject)
        
        layout.addWidget(buttons)


class KeyColumnsDialog(QDialog):
    def __init__(self, current_columns, available_headers, parent=None):
        super().__init__(parent)
        self.setWindowTitle("设置关键列")
        self.key_columns = current_columns.copy()
        self.available_headers = available_headers
        
        layout = QVBoxLayout(self)
        
        info_label = QLabel("选择用于匹配行的关键列（多选）：")
        layout.addWidget(info_label)
        
        self.column_checkboxes = []
        
        for header in available_headers:
            checkbox = QCheckBox(header)
            checkbox.setChecked(header in current_columns)
            self.column_checkboxes.append(checkbox)
            layout.addWidget(checkbox)
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        
        layout.addWidget(buttons)
    
    def get_key_columns(self):
        selected = []
        for cb in self.column_checkboxes:
            if cb.isChecked():
                selected.append(cb.text())
        return selected if selected else ['期数', '版号']


class ClearDataDialog(QDialog):
    """清空数据确认对话框"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("确认清空数据")
        self.keep_headers = True  # 默认保留列名
        
        layout = QVBoxLayout(self)
        
        info_label = QLabel("请选择清空方式：")
        layout.addWidget(info_label)
        
        # 选项1：仅清空数据（保留列名）
        self.keep_headers_radio = QRadioButton("仅清空数据（保留列名）")
        self.keep_headers_radio.setChecked(True)
        self.keep_headers_radio.clicked.connect(lambda: setattr(self, 'keep_headers', True))
        layout.addWidget(self.keep_headers_radio)
        
        # 选项2：清空数据和列名（完全重置）
        self.clear_all_radio = QRadioButton("清空数据和列名（完全重置）")
        self.clear_all_radio.clicked.connect(lambda: setattr(self, 'keep_headers', False))
        layout.addWidget(self.clear_all_radio)
        
        # 提示信息
        tip_label = QLabel("提示：列名会自动备份，可以随时恢复。")
        tip_label.setStyleSheet("color: gray; font-size: 10pt;")
        layout.addWidget(tip_label)
        
        # 按钮
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        ok_btn = buttons.button(QDialogButtonBox.Ok)
        ok_btn.setText("确认")
        buttons.accepted.connect(self.accept)
        cancel_btn = buttons.button(QDialogButtonBox.Cancel)
        cancel_btn.setText("取消")
        buttons.rejected.connect(self.reject)
        
        layout.addWidget(buttons)


class DataTableWidget(QTableWidget):
    """自定义表格控件，支持复制粘贴"""
    def __init__(self, parent=None, data_manager=None, content=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self.content = content
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
    
    def set_data_manager(self, data_manager):
        self.data_manager = data_manager
    
    def keyPressEvent(self, event):
        if event.matches(QKeySequence.Copy):
            self.copy_to_clipboard()
        elif event.matches(QKeySequence.Paste):
            self.paste_from_clipboard()
        elif event.key() == Qt.Key_Delete:
            self.delete_selected_cells()
        else:
            super().keyPressEvent(event)
    
    def show_context_menu(self, pos):
        menu = QMenu()
        
        copy_action = menu.addAction("复制")
        copy_action.setShortcut(QKeySequence.Copy)
        copy_action.triggered.connect(self.copy_to_clipboard)
        
        paste_action = menu.addAction("粘贴")
        paste_action.setShortcut(QKeySequence.Paste)
        paste_action.triggered.connect(self.paste_from_clipboard)
        
        menu.addSeparator()
        
        delete_action = menu.addAction("删除")
        delete_action.setShortcut(QKeySequence.Delete)
        delete_action.triggered.connect(self.delete_selected_cells)
        
        menu.exec_(self.mapToGlobal(pos))
    
    def copy_to_clipboard(self):
        selected_ranges = self.selectedRanges()
        if not selected_ranges:
            return
        
        text = ''
        for r in range(selected_ranges[0].topRow(), selected_ranges[0].bottomRow() + 1):
            row_text = []
            for c in range(selected_ranges[0].leftColumn(), selected_ranges[0].rightColumn() + 1):
                item = self.item(r, c)
                row_text.append(item.text() if item else '')
            text += '\t'.join(row_text) + '\n'
        
        clipboard = QApplication.clipboard()
        clipboard.setText(text.strip())
        
        if self.content:
            self.content.log(f"已复制 {selected_ranges[0].bottomRow() - selected_ranges[0].topRow() + 1} 行数据")
    
    def paste_from_clipboard(self):
        clipboard = QApplication.clipboard()
        mime_data = clipboard.mimeData()
        
        if not mime_data.hasText():
            return
        
        text = mime_data.text()
        rows = [row.strip() for row in text.strip().split('\n') if row.strip()]
        
        if not rows:
            return
        
        # 获取当前选中的单元格位置，默认为第一行第一列
        current_row = self.currentRow() if self.currentRow() >= 0 else 0
        current_col = self.currentColumn() if self.currentColumn() >= 0 else 0
        
        paste_count = 0
        self.blockSignals(True)
        
        try:
            for i, row_text in enumerate(rows):
                cols = row_text.split('\t')
                for j, cell_text in enumerate(cols):
                    target_row = current_row + i
                    target_col = current_col + j
                    
                    # 如果超过当前列数，跳过（因为列名已经定义）
                    if target_col >= self.columnCount():
                        continue
                    
                    # 如果超过当前行数，自动添加新行
                    while target_row >= self.rowCount():
                        if self.data_manager:
                            headers = self.data_manager.get_headers()
                            new_row = {h: '' for h in headers}
                            self.data_manager.add_row(new_row)
                            self.setRowCount(self.rowCount() + 1)
                    
                    # 设置单元格内容
                    item = QTableWidgetItem(cell_text)
                    self.setItem(target_row, target_col, item)
                    
                    # 同步更新到data_manager
                    if self.data_manager and target_row < self.data_manager.get_row_count():
                        headers = self.data_manager.get_headers()
                        if target_col < len(headers):
                            data = self.data_manager.get_data().copy()
                            data[target_row][headers[target_col]] = cell_text
                            self.data_manager.update_row(target_row, data[target_row])
                    
                    paste_count += 1
        finally:
            self.blockSignals(False)
        
        if self.content:
            self.content.log(f"已粘贴 {len(rows)} 行数据")
    
    def delete_selected_cells(self):
        selected_ranges = self.selectedRanges()
        if not selected_ranges:
            return
        
        delete_count = 0
        self.blockSignals(True)
        
        try:
            for r in range(selected_ranges[0].topRow(), selected_ranges[0].bottomRow() + 1):
                for c in range(selected_ranges[0].leftColumn(), selected_ranges[0].rightColumn() + 1):
                    item = self.item(r, c)
                    if item:
                        item.setText('')
                        delete_count += 1
                    
                    # 同步更新到data_manager
                    if self.data_manager and r < self.data_manager.get_row_count():
                        headers = self.data_manager.get_headers()
                        if c < len(headers):
                            data = self.data_manager.get_data().copy()
                            data[r][headers[c]] = ''
                            self.data_manager.update_row(r, data[r])
        finally:
            self.blockSignals(False)
        
        if self.content:
            self.content.log(f"已清空 {delete_count} 个单元格")


class OnePageContent(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.word_items = []
        self.output_dir = None
        self.data_manager = DataManager()
        self.template_library = TemplateLibrary()
        self.header_template_manager = HeaderTemplateManager()
        self.batch_processor = None
        self.config_file = os.path.join(os.path.dirname(__file__), '..', 'config', 'settings.json')
        self.init_ui()

        self.data_manager.data_changed.connect(self.on_data_manager_changed)
        self.data_manager.excel_file_changed.connect(self.on_excel_file_changed)

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        
        splitter = QSplitter(Qt.Vertical)
        
        top_widget = QWidget()
        top_layout = QVBoxLayout(top_widget)
        
        tab_widget = QTabWidget()
        
        data_tab = self.create_data_tab()
        word_tab = self.create_word_tab()
        process_tab = self.create_process_tab()
        
        tab_widget.addTab(data_tab, "1. 参数表管理")
        tab_widget.addTab(word_tab, "2. Word模板")
        tab_widget.addTab(process_tab, "3. 批量处理")
        
        top_layout.addWidget(tab_widget)
        
        bottom_widget = QWidget()
        bottom_layout = QVBoxLayout(bottom_widget)
        
        log_label = QLabel("操作日志：")
        log_label.setFont(QFont("Arial", 10, QFont.Bold))
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(200)
        
        bottom_layout.addWidget(log_label)
        bottom_layout.addWidget(self.log_text)
        
        splitter.addWidget(top_widget)
        splitter.addWidget(bottom_widget)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        
        main_layout.addWidget(splitter)
        
        self.refresh_data_table()
        self.update_bind_status()

    def create_data_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Excel 绑定设置
        bind_group = QGroupBox("Excel 文件绑定")
        bind_layout = QVBoxLayout(bind_group)
        
        bind_row = QHBoxLayout()
        bind_row.addWidget(QLabel("绑定文件："))
        
        self.bind_excel_edit = QLineEdit()
        self.bind_excel_edit.setReadOnly(True)
        bind_row.addWidget(self.bind_excel_edit)
        
        select_bind_btn = QPushButton("选择文件")
        select_bind_btn.clicked.connect(self.select_bind_excel)
        bind_row.addWidget(select_bind_btn)
        
        unbind_btn = QPushButton("解除绑定")
        unbind_btn.clicked.connect(self.unbind_excel)
        bind_row.addWidget(unbind_btn)
        
        bind_layout.addLayout(bind_row)
        
        # 同步策略选择
        strategy_layout = QHBoxLayout()
        strategy_layout.addWidget(QLabel("同步策略："))
        
        self.sync_strategy_combo = QComboBox()
        self.sync_strategy_combo.addItem("完全覆盖（清空后替换）", "overwrite")
        self.sync_strategy_combo.addItem("智能合并（根据关键列匹配）", "merge")
        self.sync_strategy_combo.addItem("追加模式（添加到末尾）", "append")
        self.sync_strategy_combo.currentIndexChanged.connect(self.on_sync_strategy_changed)
        strategy_layout.addWidget(self.sync_strategy_combo)
        
        # 关键列设置按钮
        self.key_columns_btn = QPushButton("设置关键列")
        self.key_columns_btn.clicked.connect(self.set_key_columns)
        strategy_layout.addWidget(self.key_columns_btn)
        
        strategy_layout.addStretch()
        bind_layout.addLayout(strategy_layout)
        
        # 同步内容选项
        content_layout = QHBoxLayout()
        self.skip_empty_rows_check = QCheckBox("只同步有值的行（跳过完全空的行）")
        self.skip_empty_rows_check.setChecked(True)
        self.skip_empty_rows_check.stateChanged.connect(self.on_skip_empty_rows_changed)
        content_layout.addWidget(self.skip_empty_rows_check)
        content_layout.addStretch()
        bind_layout.addLayout(content_layout)
        
        # 自动同步选项
        sync_row = QHBoxLayout()
        self.auto_sync_check = QCheckBox("启用自动同步")
        self.auto_sync_check.stateChanged.connect(self.on_auto_sync_changed)
        sync_row.addWidget(self.auto_sync_check)
        
        sync_preview_btn = QPushButton("预览同步")
        sync_preview_btn.clicked.connect(self.show_sync_preview)
        sync_row.addWidget(sync_preview_btn)
        
        sync_now_btn = QPushButton("立即同步")
        sync_now_btn.clicked.connect(self.sync_now)
        sync_row.addWidget(sync_now_btn)
        
        sync_row.addStretch()
        
        bind_layout.addLayout(sync_row)
        
        # 绑定状态标签
        self.bind_status_label = QLabel("当前未绑定 Excel 文件")
        self.bind_status_label.setStyleSheet("color: gray;")
        bind_layout.addWidget(self.bind_status_label)
        
        # 单向同步说明
        sync_note_label = QLabel("💡 同步说明：启用后，Excel文件变化时会询问是否同步到内置表，但内置表修改不会影响Excel文件")
        sync_note_label.setStyleSheet("color: #666; font-size: 10pt;")
        sync_note_label.setWordWrap(True)
        bind_layout.addWidget(sync_note_label)
        
        layout.addWidget(bind_group)
        
        # 参数表编辑
        group = QGroupBox("参数表编辑")
        group_layout = QVBoxLayout(group)
        
        # 列名模板选择
        template_layout = QHBoxLayout()
        template_layout.addWidget(QLabel("列名模板："))
        
        self.header_template_combo = QComboBox()
        self.header_template_combo.addItem("选择模板...", "")
        self.update_header_template_combo()
        template_layout.addWidget(self.header_template_combo)
        
        apply_template_btn = QPushButton("应用模板")
        apply_template_btn.clicked.connect(self.apply_header_template)
        template_layout.addWidget(apply_template_btn)
        
        manage_templates_btn = QPushButton("管理模板")
        manage_templates_btn.clicked.connect(self.open_header_template_manager)
        template_layout.addWidget(manage_templates_btn)
        
        template_layout.addStretch()
        group_layout.addLayout(template_layout)
        
        toolbar = QHBoxLayout()
        
        set_headers_btn = QPushButton("设置列名")
        set_headers_btn.clicked.connect(self.set_headers)
        toolbar.addWidget(set_headers_btn)
        
        add_row_btn = QPushButton("添加行")
        add_row_btn.clicked.connect(self.add_row)
        toolbar.addWidget(add_row_btn)
        
        delete_row_btn = QPushButton("删除选中行")
        delete_row_btn.clicked.connect(self.delete_row)
        toolbar.addWidget(delete_row_btn)
        
        toolbar.addStretch()
        
        copy_btn = QPushButton("复制")
        copy_btn.clicked.connect(self.copy_data)
        toolbar.addWidget(copy_btn)
        
        paste_btn = QPushButton("粘贴")
        paste_btn.clicked.connect(self.paste_data)
        toolbar.addWidget(paste_btn)
        
        import_excel_btn = QPushButton("导入Excel")
        import_excel_btn.clicked.connect(self.import_excel)
        toolbar.addWidget(import_excel_btn)
        
        export_excel_btn = QPushButton("导出Excel")
        export_excel_btn.clicked.connect(self.export_excel)
        toolbar.addWidget(export_excel_btn)
        
        clear_data_btn = QPushButton("清空数据")
        clear_data_btn.clicked.connect(self.clear_data)
        toolbar.addWidget(clear_data_btn)
        
        group_layout.addLayout(toolbar)
        
        self.data_table = DataTableWidget(data_manager=self.data_manager, content=self)
        self.data_table.setAlternatingRowColors(True)
        self.data_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.data_table.itemChanged.connect(self.on_item_changed)
        
        group_layout.addWidget(QLabel("提示：选中单元格后可使用 Ctrl+C 复制，Ctrl+V 粘贴，Delete 清空"))
        group_layout.addWidget(self.data_table)
        
        layout.addWidget(group)
        
        return widget
    
    def create_word_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        group = QGroupBox("Word模板配置")
        group_layout = QVBoxLayout(group)
        
        file_layout = QHBoxLayout()
        select_word_btn = QPushButton("📄 选择Word模板文件")
        select_word_btn.clicked.connect(self.select_word_files)
        
        select_from_library_btn = QPushButton("📚 从模板库选择")
        select_from_library_btn.clicked.connect(self.select_from_template_library)
        
        clear_word_btn = QPushButton("清空列表")
        clear_word_btn.clicked.connect(self.clear_word_files)
        
        file_layout.addWidget(select_word_btn)
        file_layout.addWidget(select_from_library_btn)
        file_layout.addWidget(clear_word_btn)
        
        group_layout.addLayout(file_layout)
        
        self.word_table = QTableWidget()
        self.word_table.setColumnCount(1)
        self.word_table.setHorizontalHeaderLabels(["Word模板文件"])
        self.word_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.word_table.setAlternatingRowColors(True)
        
        group_layout.addWidget(QLabel("已选择的模板文件："))
        group_layout.addWidget(self.word_table)
        
        layout.addWidget(group)
        
        return widget
    
    def create_process_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        group = QGroupBox("批量处理配置")
        group_layout = QFormLayout(group)
        
        # 输出目录
        self.output_dir_edit = QLineEdit()
        self.output_dir_edit.setReadOnly(True)
        
        select_output_btn = QPushButton("选择输出目录")
        select_output_btn.clicked.connect(self.select_output_dir)
        
        output_layout = QHBoxLayout()
        output_layout.addWidget(self.output_dir_edit)
        output_layout.addWidget(select_output_btn)
        
        group_layout.addRow("输出目录：", output_layout)
        
        # 输出格式选择
        format_layout = QHBoxLayout()
        self.format_combo = QComboBox()
        self.format_combo.addItem("Word文档 (*.docx)", "docx")
        self.format_combo.addItem("PDF文档 (*.pdf)", "pdf")
        self.format_combo.addItem("同时输出 Word 和 PDF", "both")
        self.format_combo.setCurrentIndex(0)
        
        format_layout.addWidget(self.format_combo)
        format_layout.addStretch()
        
        group_layout.addRow("输出格式：", format_layout)
        
        # 文件名模板
        filename_layout = QVBoxLayout()
        filename_label = QLabel("文件名模板（备用）：")
        
        self.filename_template_edit = QLineEdit()
        self.filename_template_edit.setText("{template_name}_{index}")
        
        filename_example_1 = QLabel("✅ 优先策略：直接在Word模板文件名中嵌入占位符（如：产品介绍_{期数}_{版号}.docx）")
        filename_example_1.setStyleSheet("color: darkgreen; font-size: 10pt;")
        
        filename_example_2 = QLabel("📋 备用策略：如果模板文件名无占位符，则使用上方配置的模板")
        filename_example_2.setStyleSheet("color: gray; font-size: 10pt;")
        
        filename_example_3 = QLabel("支持占位符：{template_name}（模板名）、{index}（序号）、参数列名（如{期数}、{版号}）")
        filename_example_3.setStyleSheet("color: gray; font-size: 10pt;")
        
        filename_layout.addWidget(filename_label)
        filename_layout.addWidget(self.filename_template_edit)
        filename_layout.addWidget(filename_example_1)
        filename_layout.addWidget(filename_example_2)
        filename_layout.addWidget(filename_example_3)
        
        group_layout.addRow(filename_layout)
        
        layout.addWidget(group)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        
        process_btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("开始批量处理")
        self.start_btn.setMinimumHeight(40)
        self.start_btn.setStyleSheet("font-size: 14px; font-weight: bold;")
        self.start_btn.clicked.connect(self.start_process)
        
        process_btn_layout.addStretch()
        process_btn_layout.addWidget(self.start_btn)
        process_btn_layout.addStretch()
        
        layout.addWidget(self.progress_bar)
        layout.addLayout(process_btn_layout)
        
        return widget
    
    def refresh_data_table(self):
        self.data_table.blockSignals(True)
        headers = self.data_manager.get_headers()
        data = self.data_manager.get_data()
        
        self.data_table.setRowCount(len(data))
        self.data_table.setColumnCount(len(headers))
        self.data_table.setHorizontalHeaderLabels(headers)
        
        for row_idx, row_data in enumerate(data):
            for col_idx, header in enumerate(headers):
                item = QTableWidgetItem(row_data.get(header, ''))
                self.data_table.setItem(row_idx, col_idx, item)
        
        self.data_table.blockSignals(False)
    
    def on_data_manager_changed(self):
        self.refresh_data_table()
        self.update_bind_status()
    
    def update_bind_status(self):
        bound_excel = self.data_manager.get_bound_excel()
        bound_sheet = self.data_manager.get_bound_sheet()
        auto_sync = self.data_manager.is_auto_sync_enabled()
        strategy = self.data_manager.sync_strategy
        
        if bound_excel:
            self.bind_excel_edit.setText(bound_excel)
            self.auto_sync_check.setChecked(auto_sync)
            
            # 更新同步策略
            index = self.sync_strategy_combo.findData(strategy)
            if index >= 0:
                self.sync_strategy_combo.setCurrentIndex(index)
            
            # 启用/禁用关键列按钮
            self.key_columns_btn.setEnabled(strategy == 'merge')
            
            # 更新跳过空行选项
            self.skip_empty_rows_check.setChecked(self.data_manager.skip_empty_rows)
            
            if auto_sync:
                self.bind_status_label.setText(f"已绑定：{os.path.basename(bound_excel)} [{bound_sheet}] - 单向同步（Excel→内置表）")
                self.bind_status_label.setStyleSheet("color: green;")
            else:
                self.bind_status_label.setText(f"已绑定：{os.path.basename(bound_excel)} [{bound_sheet}] - 同步已禁用")
                self.bind_status_label.setStyleSheet("color: blue;")
        else:
            self.bind_excel_edit.setText("")
            self.auto_sync_check.setChecked(False)
            self.skip_empty_rows_check.setChecked(True)
            index = self.sync_strategy_combo.findData('merge')
            if index >= 0:
                self.sync_strategy_combo.setCurrentIndex(index)
            self.key_columns_btn.setEnabled(False)
            self.bind_status_label.setText("当前未绑定 Excel 文件")
            self.bind_status_label.setStyleSheet("color: gray;")
    
    def on_sync_strategy_changed(self, index):
        strategy = self.sync_strategy_combo.itemData(index)
        self.data_manager.set_sync_strategy(strategy)
        self.key_columns_btn.setEnabled(strategy == 'merge')
        self.log(f"同步策略已设置为：{strategy}")
    
    def on_skip_empty_rows_changed(self, state):
        enabled = (state == Qt.Checked)
        self.data_manager.set_skip_empty_rows(enabled)
        if enabled:
            self.log("已启用跳过空行")
        else:
            self.log("已禁用跳过空行")
    
    def set_key_columns(self):
        headers = self.data_manager.get_headers()
        if not headers:
            # 如果当前没有列，从示例创建一些
            headers = ['期数', '版号', '募集日期', '开放日期', '客户基准利率']
        
        dialog = KeyColumnsDialog(self.data_manager.key_columns, headers, self)
        if dialog.exec_() == QDialog.Accepted:
            key_cols = dialog.get_key_columns()
            self.data_manager.set_key_columns(key_cols)
            self.log(f"关键列已设置为：{', '.join(key_cols)}")
    
    def show_sync_preview(self):
        if not self.data_manager.get_bound_excel():
            QMessageBox.information(self, "提示", "请先绑定 Excel 文件！")
            return
        
        try:
            preview = self.data_manager.sync_with_preview(
                self.data_manager.get_bound_excel(),
                self.data_manager.get_bound_sheet()
            )
            
            dialog = SyncPreviewDialog(preview, self)
            if dialog.exec_() == QDialog.Accepted:
                # 确认同步
                success = self.data_manager.sync_from_excel()
                if success:
                    self.refresh_data_table()
                    self.log("同步成功！")
                else:
                    QMessageBox.warning(self, "警告", "同步失败！")
        
        except Exception as e:
            QMessageBox.critical(self, "错误", f"同步预览失败：{str(e)}")
    
    def select_bind_excel(self):
        default_path = ""
        
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择要绑定的 Excel 文件", default_path, "Excel 文件 (*.xlsx *.xls)")
        
        if file_path:
            try:
                # 获取 sheet 选择对话框
                from openpyxl import load_workbook
                wb = load_workbook(file_path, read_only=True)
                sheet_names = wb.sheetnames
                wb.close()
                
                if sheet_names:
                    sheet_name, ok = QInputDialog.getItem(self, "选择工作表", "请选择要绑定的工作表：", sheet_names, 0, False)
                    if ok and sheet_name:
                        self.data_manager.bind_excel(file_path, sheet_name, auto_sync=False)
                        self.log(f"已绑定 Excel 文件：{file_path} [{sheet_name}]")
                        # 首次导入数据
                        self.data_manager.sync_from_excel()
                        self.refresh_data_table()
                        self.update_bind_status()
            except Exception as e:
                QMessageBox.critical(self, "错误", f"绑定失败：{str(e)}")
    
    def unbind_excel(self):
        self.data_manager.unbind_excel()
        self.log("已解除 Excel 绑定")
        self.update_bind_status()
    
    def on_auto_sync_changed(self, state):
        enabled = (state == Qt.Checked)
        self.data_manager.set_auto_sync(enabled)
        if enabled:
            self.log("已启用自动同步")
        else:
            self.log("已禁用自动同步")
        self.update_bind_status()
    
    def sync_now(self):
        if not self.data_manager.get_bound_excel():
            QMessageBox.information(self, "提示", "请先绑定 Excel 文件！")
            return
        
        try:
            success = self.data_manager.sync_from_excel()
            if success:
                self.refresh_data_table()
                self.log("已从 Excel 同步数据成功")
            else:
                QMessageBox.warning(self, "警告", "同步失败，请检查文件是否存在或是否被占用")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"同步失败：{str(e)}")
    
    def on_excel_file_changed(self, file_path):
        """Excel文件变化时触发，询问用户是否同步"""
        if not self.data_manager.is_auto_sync_enabled():
            return
        
        # 弹出确认对话框
        reply = QMessageBox.question(
            self, 
            "Excel文件已更新", 
            f"检测到绑定的Excel文件已修改：\n{os.path.basename(file_path)}\n\n是否将变更同步到内置参数表？\n\n注意：同步后将覆盖当前内置参数表中的数据，但内置表的修改不会影响Excel文件。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No  # 默认选择"否"
        )
        
        if reply == QMessageBox.Yes:
            try:
                success = self.data_manager.sync_from_excel()
                if success:
                    self.refresh_data_table()
                    self.log("已从 Excel 同步数据成功")
                else:
                    QMessageBox.warning(self, "警告", "同步失败，请检查文件是否存在或是否被占用")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"同步失败：{str(e)}")
        else:
            self.log("用户选择不同步Excel变更")
    
    def set_headers(self):
        current_headers = self.data_manager.get_headers()
        if not current_headers:
            current_headers = ["版号", "期数", "募集日期", "开放日期", "客户基准利率"]
        
        dialog = HeadersDialog(current_headers, self)
        if dialog.exec_() == QDialog.Accepted:
            new_headers = dialog.get_headers()
            self.data_manager.set_headers(new_headers)
            self.refresh_data_table()
            self.log("列名已更新")
    
    def add_row(self):
        headers = self.data_manager.get_headers()
        if not headers:
            QMessageBox.information(self, "提示", "请先设置列名！")
            return
        
        new_row = {header: '' for header in headers}
        self.data_manager.add_row(new_row)
        self.refresh_data_table()
        self.log("已添加新行")
    
    def delete_row(self):
        current_row = self.data_table.currentRow()
        if current_row >= 0:
            self.data_manager.delete_row(current_row)
            self.refresh_data_table()
            self.log(f"已删除第 {current_row + 1} 行")
        else:
            QMessageBox.information(self, "提示", "请先选择要删除的行！")
    
    def clear_data(self):
        """清空数据时弹出确认对话框，提供保留列名选项"""
        dialog = ClearDataDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            self.data_manager.clear_data(keep_headers=dialog.keep_headers)
            self.refresh_data_table()
            if dialog.keep_headers:
                self.log("已清空数据（保留列名）")
            else:
                self.log("已清空数据和列名")
    
    def copy_data(self):
        self.data_table.copy_to_clipboard()
    
    def paste_data(self):
        self.data_table.paste_from_clipboard()
    
    def import_excel(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "导入Excel参数表", "", "Excel文件 (*.xlsx *.xls)"
        )
        if file_path:
            try:
                self.data_manager.import_from_excel(file_path)
                self.refresh_data_table()
                self.log(f"已从Excel导入数据：{file_path}")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导入Excel失败：{str(e)}")
    
    def export_excel(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "导出Excel参数表", "", "Excel文件 (*.xlsx)"
        )
        if file_path:
            try:
                self.data_manager.export_to_excel(file_path)
                self.log(f"数据已导出到：{file_path}")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"导出Excel失败：{str(e)}")
    
    def on_item_changed(self, item):
        row = item.row()
        col = item.column()
        headers = self.data_manager.get_headers()
        
        if 0 <= row < self.data_manager.get_row_count() and 0 <= col < len(headers):
            data = self.data_manager.get_data().copy()
            data[row][headers[col]] = item.text()
            self.data_manager.update_row(row, data[row])
    
    def select_word_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择Word模板文件", "", "Word文件 (*.docx *.doc)"
        )
        if files:
            for file_path in files:
                # 对于普通文件，使用文件名作为显示名称和原始文件名
                filename = os.path.basename(file_path)
                self.word_items.append({
                    "path": file_path,
                    "name": filename,
                    "original_name": filename
                })
            self.update_word_table()
            self.log(f"已添加 {len(files)} 个Word模板文件")
    
    def open_template_library(self):
        """打开模板库对话框"""
        dialog = TemplateLibraryDialog(self.template_library, self)
        dialog.exec_()
    
    def open_header_template_manager(self):
        """打开列名模板管理对话框"""
        dialog = HeaderTemplateDialog(self)
        dialog.exec_()
        self.update_header_template_combo()
    
    def update_header_template_combo(self):
        """更新列名模板下拉框"""
        self.header_template_combo.blockSignals(True)
        try:
            self.header_template_combo.clear()
            self.header_template_combo.addItem("选择模板...", "")
            templates = self.header_template_manager.list_templates()
            for template in templates:
                self.header_template_combo.addItem(template.name, template.id)
        finally:
            self.header_template_combo.blockSignals(False)
    
    def apply_header_template(self):
        """应用选中的列名模板"""
        template_id = self.header_template_combo.currentData()
        if not template_id:
            QMessageBox.information(self, "提示", "请先选择一个模板！")
            return
        
        headers = self.header_template_manager.use_template(template_id)
        if headers:
            self.data_manager.set_headers(headers)
            self.refresh_data_table()
            self.log(f"已应用列名模板：{self.header_template_combo.currentText()}")
        else:
            QMessageBox.warning(self, "警告", "应用模板失败！")
    
    def select_from_template_library(self):
        """从模板库选择模板"""
        dialog = TemplateLibraryDialog(self.template_library, self)
        if dialog.exec_() == QDialog.Accepted and dialog.selected_templates:
            for template in dialog.selected_templates:
                # 对于模板库模板，使用友好名称和原始文件名
                self.word_items.append({
                    "path": template.file_path,
                    "name": template.name,
                    "original_name": template.original_filename
                })
            self.update_word_table()
            self.log(f"已从模板库添加 {len(dialog.selected_templates)} 个模板")
    
    def clear_word_files(self):
        self.word_items = []
        self.word_table.setRowCount(0)
        self.log("已清空Word模板列表")
    
    def update_word_table(self):
        self.word_table.setRowCount(len(self.word_items))
        for i, item in enumerate(self.word_items):
            # 显示友好名称
            self.word_table.setItem(i, 0, QTableWidgetItem(item["name"]))
    
    def select_output_dir(self):
        dir_path = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if dir_path:
            self.output_dir = dir_path
            self.output_dir_edit.setText(dir_path)
            self.log(f"已选择输出目录：{dir_path}")
    
    def save_config(self):
        # 保存完整的模板信息
        config = {
            'word_paths': self.word_items,
            'output_dir': self.output_dir,
            'output_format': self.format_combo.currentData(),
            'filename_template': self.filename_template_edit.text()
        }
        try:
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=4)
            self.log("配置保存成功")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存配置失败：{str(e)}")
    
    def load_config(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    # 检查是旧格式还是新格式
                    saved_paths = config.get('word_paths', [])
                    self.word_items = []
                    if saved_paths and isinstance(saved_paths[0], dict):
                        # 新格式 - 直接使用
                        self.word_items = saved_paths
                    else:
                        # 旧格式 - 转换为新格式
                        for path in saved_paths:
                            filename = os.path.basename(path)
                            self.word_items.append({
                                "path": path,
                                "name": filename,
                                "original_name": filename
                            })
                    self.output_dir = config.get('output_dir', '')
                    
                    output_format = config.get('output_format', 'docx')
                    filename_template = config.get('filename_template', '{template_name}_{index}')
                    
                    # 恢复输出格式
                    index = self.format_combo.findData(output_format)
                    if index >= 0:
                        self.format_combo.setCurrentIndex(index)
                    
                    # 恢复文件名模板
                    self.filename_template_edit.setText(filename_template)
                    
                    if self.output_dir:
                        self.output_dir_edit.setText(self.output_dir)
                    
                    self.update_word_table()
                    self.refresh_data_table()
                    self.log("配置加载成功")
            except Exception as e:
                QMessageBox.warning(self, "警告", f"加载配置失败：{str(e)}")
        else:
            self.log("未找到配置文件")
    
    def start_process(self):
        if self.data_manager.get_row_count() == 0:
            QMessageBox.warning(self, "警告", "请先添加参数数据！")
            return
        if not self.word_items:
            QMessageBox.warning(self, "警告", "请先选择Word模板文件！")
            return
        if not self.output_dir:
            QMessageBox.warning(self, "警告", "请先选择输出目录！")
            return
        
        output_format = self.format_combo.currentData()
        filename_template = self.filename_template_edit.text()
        
        # 转换为新的格式传递给BatchProcessor
        word_templates = []
        for item in self.word_items:
            word_templates.append({
                "path": item["path"],
                "display_name": item["name"],
                "original_name": item.get("original_name", item["name"])
            })
        
        self.start_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        self.batch_processor = BatchProcessor(
            None,
            word_templates,
            self.output_dir,
            self.data_manager,
            output_format,
            filename_template
        )
        self.batch_processor.progress_updated.connect(self.on_progress_updated)
        self.batch_processor.finished.connect(self.on_process_finished)
        self.batch_processor.start()
    
    def on_progress_updated(self, progress, message):
        self.progress_bar.setValue(progress)
        self.log(message)
    
    def on_process_finished(self, success, message):
        self.start_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        if success:
            QMessageBox.information(self, "完成", message)
        else:
            QMessageBox.critical(self, "错误", message)
        
        self.log(message)
    
    def stop_batch_processor(self):
        if self.batch_processor and self.batch_processor.isRunning():
            self.batch_processor.stop()
            self.batch_processor.wait()

    def show_about(self):
        QMessageBox.about(
            self, "关于", 
            "一页通 - 金融产品文档自动化工具\n\n"
            "版本：2.4.0\n"
            "功能：\n"
            "- 内置参数表管理\n"
            "- Excel导入/导出\n"
            "- Excel绑定自动同步\n"
            "- 输出格式选择（Word/PDF）\n"
            "- 批量替换Word文档内容\n"
            "- 支持复制粘贴\n"
            "- 列名自动备份与恢复\n"
            "- 列名模板管理\n"
            "- 模板库管理\n\n"
            "快捷键：Ctrl+C 复制，Ctrl+V 粘贴，Delete 清空"
        )
    
    def log(self, message):
        self.log_text.append(message)
