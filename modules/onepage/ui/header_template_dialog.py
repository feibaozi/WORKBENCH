from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QPushButton, QLineEdit,
                             QLabel, QGroupBox, QDialogButtonBox, QMessageBox, QInputDialog)
from PyQt5.QtCore import Qt
from ..core.header_template_manager import HeaderTemplateManager


class HeaderTemplateDialog(QDialog):
    """列名模板管理对话框"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("列名模板管理")
        self.setMinimumSize(800, 500)
        
        self.template_manager = HeaderTemplateManager()
        
        self.selected_template_id = None
        
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # 搜索框
        search_layout = QHBoxLayout()
        search_label = QLabel("搜索：")
        self.search_edit = QLineEdit()
        self.search_edit.textChanged.connect(self.refresh_template_list)
        search_layout.addWidget(search_label)
        search_layout.addWidget(self.search_edit)
        search_layout.addStretch()
        
        layout.addLayout(search_layout)
        
        # 模板列表
        self.template_table = QTableWidget()
        self.template_table.setColumnCount(4)
        self.template_table.setHorizontalHeaderLabels(["模板名称", "列名预览", "创建时间", "使用次数"])
        self.template_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.template_table.setAlternatingRowColors(True)
        self.template_table.itemSelectionChanged.connect(self.on_template_selected)
        
        layout.addWidget(self.template_table)
        
        # 操作按钮
        button_layout = QHBoxLayout()
        
        self.add_btn = QPushButton("新建模板")
        self.add_btn.clicked.connect(self.add_template)
        
        self.edit_btn = QPushButton("编辑模板")
        self.edit_btn.clicked.connect(self.edit_template)
        self.edit_btn.setEnabled(False)
        
        self.delete_btn = QPushButton("删除模板")
        self.delete_btn.clicked.connect(self.delete_template)
        self.delete_btn.setEnabled(False)
        
        self.apply_btn = QPushButton("应用模板")
        self.apply_btn.clicked.connect(self.apply_template)
        self.apply_btn.setEnabled(False)
        
        button_layout.addWidget(self.add_btn)
        button_layout.addWidget(self.edit_btn)
        button_layout.addWidget(self.delete_btn)
        button_layout.addWidget(self.apply_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        # 预览区域
        preview_group = QGroupBox("当前模板预览")
        preview_layout = QVBoxLayout(preview_group)
        
        self.preview_label = QLabel("请选择一个模板查看详情")
        self.preview_label.setWordWrap(True)
        
        preview_layout.addWidget(self.preview_label)
        layout.addWidget(preview_group)
        
        # 底部按钮
        close_button = QPushButton("关闭")
        close_button.clicked.connect(self.close)
        button_layout2 = QHBoxLayout()
        button_layout2.addStretch()
        button_layout2.addWidget(close_button)
        layout.addLayout(button_layout2)
        
        self.refresh_template_list()
    
    def refresh_template_list(self):
        keyword = self.search_edit.text()
        templates = self.template_manager.search_templates(keyword)
        
        self.template_table.setRowCount(0)
        
        for template in templates:
            row = self.template_table.rowCount()
            self.template_table.insertRow(row)
            
            self.template_table.setItem(row, 0, QTableWidgetItem(template.name))
            headers_preview = ", ".join(template.headers[:5]) + ("..." if len(template.headers) > 5 else "")
            self.template_table.setItem(row, 1, QTableWidgetItem(headers_preview))
            self.template_table.setItem(row, 2, QTableWidgetItem(template.created_at[:19]))
            self.template_table.setItem(row, 3, QTableWidgetItem(str(template.used_count)))
            
            # 存储模板ID
            self.template_table.item(row, 0).setData(Qt.UserRole, template.id)
    
    def on_template_selected(self):
        selected_items = self.template_table.selectedItems()
        if selected_items:
            self.selected_template_id = selected_items[0].data(Qt.UserRole)
            self.edit_btn.setEnabled(True)
            self.delete_btn.setEnabled(True)
            self.apply_btn.setEnabled(True)
            self.update_preview()
        else:
            self.selected_template_id = None
            self.edit_btn.setEnabled(False)
            self.delete_btn.setEnabled(False)
            self.apply_btn.setEnabled(False)
            self.preview_label.setText("请选择一个模板查看详情")
    
    def update_preview(self):
        if self.selected_template_id:
            template = self.template_manager.get_template(self.selected_template_id)
            if template:
                headers_str = "\n".join([f"- {h}" for h in template.headers])
                self.preview_label.setText(f"模板名称：{template.name}\n\n列名列表：\n{headers_str}\n\n创建时间：{template.created_at[:19]}\n使用次数：{template.used_count}")
    
    def add_template(self):
        # 获取当前列名（如果有）
        main_window = self.parent()
        current_headers = []
        if hasattr(main_window, 'data_manager'):
            current_headers = main_window.data_manager.get_headers()
        
        # 输入模板名称
        name, ok = QInputDialog.getText(self, "新建模板", "请输入模板名称：")
        if not ok or not name.strip():
            return
        
        if self.template_manager.is_name_exists(name.strip()):
            QMessageBox.warning(self, "警告", "该名称已存在！")
            return
        
        # 如果当前没有列名，让用户输入
        if not current_headers:
            headers_str, ok = QInputDialog.getText(self, "设置列名", "请输入列名，用逗号分隔：")
            if not ok or not headers_str.strip():
                return
            headers = [h.strip() for h in headers_str.split(',') if h.strip()]
        else:
            headers = current_headers
        
        if not headers:
            QMessageBox.warning(self, "警告", "请至少输入一个列名！")
            return
        
        self.template_manager.add_template(name.strip(), headers)
        self.refresh_template_list()
        QMessageBox.information(self, "成功", "模板创建成功！")
    
    def edit_template(self):
        if not self.selected_template_id:
            return
        
        template = self.template_manager.get_template(self.selected_template_id)
        if not template:
            return
        
        # 编辑名称
        name, ok = QInputDialog.getText(self, "编辑模板", "请输入新的模板名称：", text=template.name)
        if not ok or not name.strip():
            return
        
        if name.strip() != template.name and self.template_manager.is_name_exists(name.strip()):
            QMessageBox.warning(self, "警告", "该名称已存在！")
            return
        
        # 编辑列名
        headers_str = ", ".join(template.headers)
        new_headers_str, ok = QInputDialog.getText(self, "编辑列名", "请输入列名，用逗号分隔：", text=headers_str)
        if not ok:
            return
        
        headers = [h.strip() for h in new_headers_str.split(',') if h.strip()]
        if not headers:
            QMessageBox.warning(self, "警告", "请至少输入一个列名！")
            return
        
        self.template_manager.update_template(
            self.selected_template_id, 
            name=name.strip(), 
            headers=headers
        )
        self.refresh_template_list()
        QMessageBox.information(self, "成功", "模板更新成功！")
    
    def delete_template(self):
        if not self.selected_template_id:
            return
        
        template = self.template_manager.get_template(self.selected_template_id)
        if not template:
            return
        
        reply = QMessageBox.question(self, "确认删除", f"确定要删除模板「{template.name}」吗？",
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.template_manager.delete_template(self.selected_template_id)
            self.refresh_template_list()
            self.selected_template_id = None
            self.edit_btn.setEnabled(False)
            self.delete_btn.setEnabled(False)
            self.apply_btn.setEnabled(False)
            self.preview_label.setText("请选择一个模板查看详情")
            QMessageBox.information(self, "成功", "模板已删除！")
    
    def apply_template(self):
        if not self.selected_template_id:
            return
        
        headers = self.template_manager.use_template(self.selected_template_id)
        if headers:
            main_window = self.parent()
            if hasattr(main_window, 'data_manager'):
                main_window.data_manager.set_headers(headers)
                main_window.refresh_data_table()
                QMessageBox.information(self, "成功", "模板已应用！")
                self.refresh_template_list()  # 更新使用次数
            else:
                QMessageBox.warning(self, "警告", "无法找到数据管理器！")
        else:
            QMessageBox.warning(self, "警告", "应用模板失败！")