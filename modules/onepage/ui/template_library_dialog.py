from PyQt5.QtWidgets import (QDialog, QWidget, QVBoxLayout, QHBoxLayout, 
                              QLabel, QPushButton, QTableWidget, QTableWidgetItem, 
                              QHeaderView, QLineEdit, QComboBox, QMessageBox, 
                              QFileDialog, QInputDialog, QSplitter, QGroupBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from ..core.template_library import TemplateLibrary
import os


class TemplateLibraryDialog(QDialog):
    """模板库主对话框"""
    def __init__(self, template_library=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("模板库管理")
        self.setMinimumSize(1000, 700)
        self.template_library = template_library or TemplateLibrary()
        self.selected_templates = []
        self.init_ui()
        self.refresh_template_list()
    
    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        
        splitter = QSplitter(Qt.Vertical)
        
        # 顶部控制面板
        control_panel = self.create_control_panel()
        splitter.addWidget(control_panel)
        
        # 模板列表区域
        list_panel = self.create_list_panel()
        splitter.addWidget(list_panel)
        
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 4)
        
        layout.addWidget(splitter)
        
        # 底部按钮区域
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.select_btn = QPushButton("选中模板")
        self.select_btn.clicked.connect(self.select_templates)
        self.select_btn.setMinimumWidth(120)
        button_layout.addWidget(self.select_btn)
        
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.accept)
        self.close_btn.setMinimumWidth(120)
        button_layout.addWidget(self.close_btn)
        
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
    
    def create_control_panel(self):
        """创建控制面板"""
        panel = QGroupBox("模板管理")
        layout = QHBoxLayout(panel)
        
        # 搜索框
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("搜索模板（名称、分类、标签")
        self.search_edit.textChanged.connect(self.search_templates)
        layout.addWidget(self.search_edit)
        
        # 分类筛选
        layout.addWidget(QLabel("分类："))
        self.category_combo = QComboBox()
        self.category_combo.addItem("全部", "all")
        self.category_combo.currentIndexChanged.connect(self.filter_by_category)
        layout.addWidget(self.category_combo)
        
        layout.addStretch()
        
        # 操作按钮
        self.upload_btn = QPushButton("📤 上传模板")
        self.upload_btn.clicked.connect(self.upload_templates)
        layout.addWidget(self.upload_btn)
        
        self.refresh_btn = QPushButton("🔄 刷新")
        self.refresh_btn.clicked.connect(self.refresh_template_list)
        layout.addWidget(self.refresh_btn)
        
        return panel
    
    def create_list_panel(self):
        """创建模板列表面板"""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        
        # 表格
        self.table = QTableWidget()
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.MultiSelection)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.itemDoubleClicked.connect(self.on_item_double_clicked)
        
        self.setup_table_headers()
        layout.addWidget(self.table)
        
        # 表格操作按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.rename_btn = QPushButton("重命名")
        self.rename_btn.clicked.connect(self.rename_template)
        btn_layout.addWidget(self.rename_btn)
        
        self.categorize_btn = QPushButton("分类管理")
        self.categorize_btn.clicked.connect(self.manage_categories)
        btn_layout.addWidget(self.categorize_btn)
        
        self.update_file_btn = QPushButton("更新文件")
        self.update_file_btn.clicked.connect(self.update_template_file)
        btn_layout.addWidget(self.update_file_btn)
        
        self.delete_btn = QPushButton("删除")
        self.delete_btn.clicked.connect(self.delete_template)
        btn_layout.addWidget(self.delete_btn)
        
        btn_layout.addStretch()
        
        layout.addLayout(btn_layout)
        
        return panel
    
    def setup_table_headers(self):
        """设置表格列"""
        headers = ["名称", "分类", "标签", "原始文件名", "创建时间", "更新时间"]
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
    
    def refresh_template_list(self):
        """刷新模板列表"""
        self.table.setRowCount(0)
        self.table.clearContents()
        
        # 更新分类选项
        self.update_category_combo()
        
        # 获取要显示的模板
        current_category = self.category_combo.currentData()
        if current_category == "all":
            templates = self.template_library.get_templates()
        else:
            templates = self.template_library.get_templates_by_category(current_category)
        
        # 搜索过滤 - 暂时断开搜索框信号，防止递归
        self.search_edit.blockSignals(True)
        try:
            search_text = self.search_edit.text().strip()
            if search_text:
                templates = self.template_library.search_templates(search_text)
        finally:
            self.search_edit.blockSignals(False)
        
        # 填充表格
        for template in templates:
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            self.table.setItem(row, 0, QTableWidgetItem(template.name))
            self.table.setItem(row, 1, QTableWidgetItem(template.category))
            self.table.setItem(row, 2, QTableWidgetItem(", ".join(template.tags)))
            self.table.setItem(row, 3, QTableWidgetItem(template.original_filename))
            self.table.setItem(row, 4, QTableWidgetItem(template.created_at.strftime("%Y-%m-%d %H:%M")))
            self.table.setItem(row, 5, QTableWidgetItem(template.updated_at.strftime("%Y-%m-%d %H:%M")))
        
            # 存储模板ID到第一列的隐藏列
            self.table.item(row, 0).setData(Qt.UserRole, template.id)
    
    def update_category_combo(self):
        """更新分类下拉框"""
        # 暂时断开信号，防止递归调用
        self.category_combo.blockSignals(True)
        
        try:
            current_text = self.category_combo.currentText()
            self.category_combo.clear()
            self.category_combo.addItem("全部", "all")
            
            categories = self.template_library.get_categories()
            for category in categories:
                self.category_combo.addItem(category, category.lower())
            
            # 恢复之前选中的分类
            index = self.category_combo.findText(current_text)
            if index >= 0:
                self.category_combo.setCurrentIndex(index)
        finally:
            # 恢复信号连接
            self.category_combo.blockSignals(False)
    
    def search_templates(self):
        """搜索模板"""
        self.refresh_template_list()
    
    def filter_by_category(self):
        """按分类筛选"""
        self.refresh_template_list()
    
    def upload_templates(self):
        """上传模板"""
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "选择模板文件",
            "",
            "Word模板文件 (*.docx *.doc);;所有文件 (*.*)"
        )
        
        if not files:
            return
        
        # 询问分类
        category, ok = QInputDialog.getItem(self, "选择分类", "请选择或输入模板分类：",
                                      self.template_library.get_categories())
        
        if not ok:
            category = "默认"
        
        # 逐个添加模板
        success_count = 0
        failed_files = []
        
        for file_path in files:
            try:
                self.template_library.add_template(file_path, category=category)
                success_count += 1
            except Exception as e:
                failed_files.append((os.path.basename(file_path), str(e)))
        
        if success_count > 0:
            QMessageBox.information(self, "成功", f"成功上传 {success_count} 个模板！")
        
        if failed_files:
            error_msg = "以下文件上传失败：\n"
            for filename, error in failed_files:
                error_msg += f"• {filename}: {error}\n"
            QMessageBox.warning(self, "部分失败", error_msg)
        
        self.refresh_template_list()
    
    def rename_template(self):
        """重命名模板"""
        selected_rows = self.table.selectionModel().selectedRows()
        if len(selected_rows) != 1:
            QMessageBox.warning(self, "提示", "请先选中一个模板！")
            return
        
        row = selected_rows[0].row()
        template_id = self.table.item(row, 0).data(Qt.UserRole)
        template = self.template_library.get_template_by_id(template_id)
        
        if not template:
            return
        
        new_name, ok = QInputDialog.getText(self, "重命名模板", "请输入新的模板名称：", text=template.name)
        
        if ok and new_name.strip():
            try:
                self.template_library.update_template(template_id, name=new_name.strip())
                self.refresh_template_list()
            except Exception as e:
                QMessageBox.critical(self, "错误", f"重命名失败：{e}")
    
    def manage_categories(self):
        """分类管理"""
        selected_rows = self.table.selectionModel().selectedRows()
        if len(selected_rows) == 0:
            QMessageBox.warning(self, "提示", "请先选中模板！")
            return
        
        categories = self.template_library.get_categories()
        category, ok = QInputDialog.getItem(self, "选择分类", "请选择或输入新的分类：", categories + ["新建分类"])
        
        if ok and category.strip():
            for index in selected_rows:
                row = index.row()
                template_id = self.table.item(row, 0).data(Qt.UserRole)
                try:
                    self.template_library.update_template(template_id, category=category.strip())
                except Exception as e:
                    print(f"更新分类失败：{e}")
            
            self.refresh_template_list()
    
    def update_template_file(self):
        """更新模板文件"""
        selected_rows = self.table.selectionModel().selectedRows()
        if len(selected_rows) != 1:
            QMessageBox.warning(self, "提示", "请先选中一个模板！")
            return
        
        row = selected_rows[0].row()
        template_id = self.table.item(row, 0).data(Qt.UserRole)
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择新的模板文件",
            "",
            "Word模板文件 (*.docx *.doc)"
        )
        
        if file_path:
            try:
                self.template_library.update_template_file(template_id, file_path)
                self.refresh_template_list()
                QMessageBox.information(self, "成功", "模板文件已更新！")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"更新失败：{e}")
    
    def delete_template(self):
        """删除模板"""
        selected_rows = self.table.selectionModel().selectedRows()
        if len(selected_rows) == 0:
            QMessageBox.warning(self, "提示", "请先选中要删除的模板！")
            return
        
        reply = QMessageBox.question(
            self,
            "确认删除",
            f"确定要删除选中的 {len(selected_rows)} 个模板吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            template_ids = []
            for index in selected_rows:
                row = index.row()
                template_id = self.table.item(row, 0).data(Qt.UserRole)
                template_ids.append(template_id)
            
            for template_id in template_ids:
                try:
                    self.template_library.delete_template(template_id)
                except Exception as e:
                    QMessageBox.warning(self, "警告", f"删除部分失败：{e}")
            
            self.refresh_template_list()
    
    def on_item_double_clicked(self, item):
        """双击选中模板"""
        self.select_templates()
    
    def select_templates(self):
        """确认选择的模板"""
        selected_rows = self.table.selectionModel().selectedRows()
        if len(selected_rows) == 0:
            QMessageBox.warning(self, "提示", "请先选中模板！")
            return
        
        self.selected_templates = []
        for index in selected_rows:
            row = index.row()
            template_id = self.table.item(row, 0).data(Qt.UserRole)
            template = self.template_library.get_template_by_id(template_id)
            if template:
                self.selected_templates.append(template)
        
        self.accept()
    
    def get_selected_template_paths(self):
        """获取选中的模板文件路径"""
        paths = []
        for template in self.selected_templates:
            paths.append(template.file_path)
        return paths
