import sys
from pathlib import Path
from typing import List, Optional
from threading import Thread

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QTextEdit, QTableWidget, QTableWidgetItem,
    QFileDialog, QMessageBox, QHeaderView, QGroupBox,
    QTabWidget, QLineEdit, QSpinBox, QComboBox, QProgressBar,
    QSplitter, QDialog, QDialogButtonBox, QFormLayout, QCheckBox,
    QInputDialog
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject, QTimer
from PyQt5.QtGui import QFont

from models import FileItem, FileStatus, get_status_display
from dialogs import ReprocessConfirmDialog
from config import ConfigManager
from processor import DocumentProcessor
from llm_client import LLMClient
from logger import get_log_manager, LogViewerDialog, get_logger
from concurrent_processor import ConcurrentProcessor
from prompt import TemplateManager, PromptTemplate, PromptOptimizer
from cost import CostTracker, CostCalculator, BudgetManager, CostAnalyzer
from db import HistoryManager, HistoryRecord
from dashboard import CostDashboard, StatsDashboard
from appearance import AppearanceConfig, AppearanceSettingsDialog, ThemeManager
from widgets.resizable_text_edit import ResizableTextEdit
from utils.exceptions import (
    DocSummarizerError, ExtractionError, APIError, RateLimitError,
    AuthenticationError, NetworkError, ValidationError, ConfigurationError,
    RetryExhaustedError, get_user_friendly_message
)
from utils.error_handler import GUIErrorHandler, log_and_show_error

logger = get_logger(__name__)


class WorkerSignals(QObject):
    progress = pyqtSignal(str, int, int)
    finished = pyqtSignal(object)
    error = pyqtSignal(str)
    prompt_optimized = pyqtSignal(str, int)
    prompt_error = pyqtSignal(str)


class SettingsDialog(QDialog):
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("⚙️ API配置")
        self.setMinimumWidth(550)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout()

        tabs = QTabWidget()

        api_tab = QWidget()
        api_layout = QFormLayout()

        info_label = QLabel("💡 推荐：使用 硅基流动（默认已选中）")
        info_label.setStyleSheet("color: #2563eb; padding: 8px; font-weight: bold;")
        api_layout.addRow(info_label)
        
        self.provider_combo = QComboBox()
        providers = self.config.get_all_providers()
        for provider_id in providers:
            provider_info = self.config.get_provider_info(provider_id)
            display_name = provider_info.get("name", provider_id) if provider_info else provider_id
            self.provider_combo.addItem(display_name, provider_id)
        
        current_provider = self.config.get("api.provider", "silicon")
        provider_index = self.provider_combo.findData(current_provider)
        if provider_index >= 0:
            self.provider_combo.setCurrentIndex(provider_index)
        
        self.provider_combo.currentIndexChanged.connect(self._on_provider_changed)
        api_layout.addRow("选择提供商:", self.provider_combo)

        self.base_url_edit = QLineEdit()
        self.base_url_edit.setPlaceholderText("API地址")
        api_layout.addRow("API地址:", self.base_url_edit)

        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        self.api_key_edit.setPlaceholderText("输入您的API Key")
        api_layout.addRow("API Key:", self.api_key_edit)

        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        api_layout.addRow("模型:", self.model_combo)
        
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: gray; font-style: italic; padding: 5px;")
        api_layout.addRow("状态:", self.status_label)
        
        self.help_label = QLabel("")
        self.help_label.setStyleSheet("color: #666; font-size: 11px; padding: 8px; background: #f3f4f6; border-radius: 4px;")
        self.help_label.setWordWrap(True)
        api_layout.addRow("说明:", self.help_label)

        self.temp_spin = QSpinBox()
        self.temp_spin.setRange(0, 100)
        self.temp_spin.setSingleStep(5)
        api_layout.addRow("温度 (x100):", self.temp_spin)

        self.max_tokens_spin = QSpinBox()
        self.max_tokens_spin.setRange(500, 8000)
        self.max_tokens_spin.setSingleStep(500)
        api_layout.addRow("最大Token:", self.max_tokens_spin)

        api_tab.setLayout(api_layout)
        tabs.addTab(api_tab, "API配置")

        prompt_tab = QWidget()
        prompt_layout = QVBoxLayout()

        self.use_custom_check = QCheckBox("使用自定义提示词")
        self.use_custom_check.setChecked(self.config.get("prompt.use_custom", False))
        prompt_layout.addWidget(self.use_custom_check)

        self.custom_prompt_edit = QTextEdit()
        self.custom_prompt_edit.setPlaceholderText("输入自定义提示词...")
        self.custom_prompt_edit.setMinimumHeight(150)
        prompt_layout.addWidget(self.custom_prompt_edit)

        prompt_tab.setLayout(prompt_layout)
        tabs.addTab(prompt_tab, "提示词设置")

        # 性能设置标签页
        performance_tab = QWidget()
        perf_layout = QVBoxLayout()

        # 并发设置
        concurrency_group = QGroupBox("⚡ 并发设置")
        concurrency_layout = QFormLayout()

        self.use_concurrent_check = QCheckBox("启用并发处理（推荐）")
        self.use_concurrent_check.setChecked(True)
        concurrency_layout.addRow(self.use_concurrent_check)

        self.max_workers_spin = QSpinBox()
        self.max_workers_spin.setRange(1, 16)
        self.max_workers_spin.setSingleStep(1)
        self.max_workers_spin.setValue(self.config.get("concurrency.max_workers", 4))
        concurrency_layout.addRow("最大线程数:", self.max_workers_spin)

        # 添加提示
        workers_hint = QLabel("💡 推荐: 4核CPU用4，8核CPU用6-8")
        workers_hint.setStyleSheet("color: #666; font-size: 10px; padding: 4px;")
        concurrency_layout.addRow("", workers_hint)

        self.qps_spin = QSpinBox()
        self.qps_spin.setRange(1, 100)
        self.qps_spin.setSingleStep(1)
        self.qps_spin.setValue(int(self.config.get("concurrency.qps_limit", 2.0)))
        concurrency_layout.addRow("QPS限制:", self.qps_spin)

        qps_hint = QLabel("💡 硅基流动/通义千问推荐2-5，OpenAI推荐3-10")
        qps_hint.setStyleSheet("color: #666; font-size: 10px; padding: 4px;")
        concurrency_layout.addRow("", qps_hint)

        concurrency_group.setLayout(concurrency_layout)
        perf_layout.addWidget(concurrency_group)

        # 性能说明
        info_group = QGroupBox("📊 说明")
        info_layout = QVBoxLayout()
        info_text = (
            "• 并发处理可以大幅提升批量文件的处理速度\n"
            "• 线程太多可能导致服务器限流，太少则无法充分利用\n"
            "• QPS限制控制每秒请求数，防止服务器拒绝\n"
            "• 建议开始设为保守值，稳定后再提升"
        )
        info_label = QLabel(info_text)
        info_label.setStyleSheet("color: #555; padding: 8px;")
        info_layout.addWidget(info_label)
        info_group.setLayout(info_layout)
        perf_layout.addWidget(info_group)

        performance_tab.setLayout(perf_layout)
        tabs.addTab(performance_tab, "⚡ 性能设置")

        layout.addWidget(tabs)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._save_and_close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.setLayout(layout)
        self._load_settings()

    def _load_settings(self):
        provider = self.config.get("api.provider", "silicon")
        
        provider_info = self.config.get_provider_info(provider)
        if provider_info and "notes" in provider_info:
            self.help_label.setText(provider_info["notes"])
        
        self.base_url_edit.setText(self.config.get(f"api.{provider}.base_url", ""))
        self.api_key_edit.setText(self.config.get_api_key(provider) or "")
        self._update_status_label(provider)
        self._update_model_list(provider)
        
        current_model = self.config.get(f"api.{provider}.model", "")
        index = self.model_combo.findText(current_model)
        if index >= 0:
            self.model_combo.setCurrentIndex(index)
        elif current_model:
            self.model_combo.addItem(current_model)
            self.model_combo.setCurrentText(current_model)
        
        self.temp_spin.setValue(int(self.config.get(f"api.{provider}.temperature", 0.7) * 100))
        self.max_tokens_spin.setValue(self.config.get(f"api.{provider}.max_tokens", 2000))
        self.custom_prompt_edit.setText(self.config.get("prompt.global_prompt", ""))

    def _update_status_label(self, provider: str):
        api_key = self.config.get_api_key(provider)
        if api_key:
            self.status_label.setText("✅ 已配置")
            self.status_label.setStyleSheet("color: #059669; font-weight: bold;")
        else:
            self.status_label.setText("⚠️ 请输入API Key")
            self.status_label.setStyleSheet("color: #dc2626; font-weight: bold;")

    def _get_provider_name(self, provider_id: str) -> str:
        provider_info = self.config.get_provider_info(provider_id)
        if provider_info:
            return provider_info.get("name", provider_id)
        return provider_id

    def _update_model_list(self, provider: str):
        self.model_combo.clear()
        try:
            models = self.config.get_provider_models(provider)
            if models:
                self.model_combo.addItems(models)
        except Exception as e:
            print(f"加载模型列表失败: {e}")

    def _on_provider_changed(self, index: int):
        QTimer.singleShot(150, self._apply_provider_change)

    def _apply_provider_change(self):
        try:
            provider_id = self.provider_combo.currentData()
            if not provider_id:
                return
            
            provider_info = self.config.get_provider_info(provider_id)
            if provider_info and "notes" in provider_info:
                self.help_label.setText(provider_info["notes"])
            
            base_url = self.config.get_provider_base_url(provider_id)
            if base_url:
                self.base_url_edit.setText(base_url)
            
            self._update_model_list(provider_id)
            self.temp_spin.setValue(int(self.config.get(f"api.{provider_id}.temperature", 0.7) * 100))
            self.max_tokens_spin.setValue(self.config.get(f"api.{provider_id}.max_tokens", 2000))
            
            api_key = self.config.get_api_key(provider_id)
            if api_key:
                self.api_key_edit.setText(api_key)
            
            saved_model = self.config.get(f"api.{provider_id}.model", "")
            if saved_model:
                idx = self.model_combo.findText(saved_model)
                if idx >= 0:
                    self.model_combo.setCurrentIndex(idx)
                else:
                    self.model_combo.addItem(saved_model)
                    self.model_combo.setCurrentText(saved_model)
            elif self.model_combo.count() > 0:
                self.model_combo.setCurrentIndex(0)
            
            self._update_status_label(provider_id)
                
        except Exception as e:
            QMessageBox.warning(self, "提示", f"加载配置时出错: {str(e)}")

    def _save_and_close(self):
        provider = self.provider_combo.currentData()
        api_key = self.api_key_edit.text().strip()
        
        if not api_key:
            reply = QMessageBox.question(
                self,
                "确认",
                "API Key为空，确定要保存吗？",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.No:
                return
        
        self.config.set("api.provider", provider)
        self.config.set(f"api.{provider}.base_url", self.base_url_edit.text())
        self.config.set(f"api.{provider}.model", self.model_combo.currentText())
        self.config.set(f"api.{provider}.temperature", self.temp_spin.value() / 100.0)
        self.config.set(f"api.{provider}.max_tokens", self.max_tokens_spin.value())
        self.config.set_api_key(api_key, provider)
        self.config.set("prompt.use_custom", self.use_custom_check.isChecked())
        self.config.set("prompt.global_prompt", self.custom_prompt_edit.toPlainText())
        
        # 保存性能设置
        self.config.set("concurrency.max_workers", self.max_workers_spin.value())
        self.config.set("concurrency.qps_limit", float(self.qps_spin.value()))
        
        if api_key:
            QMessageBox.information(self, "成功", f"✅ 配置已保存！")
        
        self.accept()


class PromptOptimizerDialog(QDialog):
    """提示词优化器对话框"""
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        self.template_manager = TemplateManager()
        self.current_template: Optional[PromptTemplate] = None
        self.setWindowTitle("🎨 提示词优化器")
        self.setMinimumWidth(900)
        self.setMinimumHeight(600)
        self._init_ui()
    
    def _init_ui(self):
        layout = QHBoxLayout()
        
        # 左侧模板列表
        left_panel = QWidget()
        left_layout = QVBoxLayout()
        
        # 搜索框
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索模板...")
        left_layout.addWidget(self.search_edit)
        
        # 模板列表
        self.template_list = QTableWidget()
        self.template_list.setColumnCount(2)
        self.template_list.setHorizontalHeaderLabels(["⭐", "模板名称"])
        self.template_list.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.template_list.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.template_list.setSelectionBehavior(QTableWidget.SelectRows)
        self.template_list.setSelectionMode(QTableWidget.SingleSelection)
        self.template_list.itemClicked.connect(self._on_template_selected)
        left_layout.addWidget(self.template_list)
        
        left_panel.setLayout(left_layout)
        layout.addWidget(left_panel, stretch=1)
        
        # 右侧编辑器
        right_panel = QWidget()
        right_layout = QVBoxLayout()
        
        # 模板信息
        info_group = QGroupBox("📋 模板信息")
        info_layout = QFormLayout()
        
        self.template_name_label = QLabel("-")
        info_layout.addRow("名称:", self.template_name_label)
        
        self.template_desc_label = QLabel("-")
        self.template_desc_label.setWordWrap(True)
        info_layout.addRow("描述:", self.template_desc_label)
        
        self.template_lang_label = QLabel("-")
        info_layout.addRow("语言:", self.template_lang_label)
        
        self.template_types_label = QLabel("-")
        info_layout.addRow("适用类型:", self.template_types_label)
        
        info_group.setLayout(info_layout)
        right_layout.addWidget(info_group)
        
        # 编辑器
        editor_group = QGroupBox("✏️ 提示词编辑")
        editor_layout = QVBoxLayout()
        
        self.prompt_edit = QTextEdit()
        self.prompt_edit.setMinimumHeight(200)
        editor_layout.addWidget(self.prompt_edit)
        
        # 变量插入栏
        var_layout = QHBoxLayout()
        var_layout.addWidget(QLabel("变量:"))
        
        self.var_filename_btn = QPushButton("{filename}")
        self.var_filename_btn.clicked.connect(lambda: self._insert_var("{filename}"))
        var_layout.addWidget(self.var_filename_btn)
        
        self.var_filetype_btn = QPushButton("{filetype}")
        self.var_filetype_btn.clicked.connect(lambda: self._insert_var("{filetype}"))
        var_layout.addWidget(self.var_filetype_btn)
        
        self.var_date_btn = QPushButton("{date}")
        self.var_date_btn.clicked.connect(lambda: self._insert_var("{date}"))
        var_layout.addWidget(self.var_date_btn)
        
        self.var_now_btn = QPushButton("{now}")
        self.var_now_btn.clicked.connect(lambda: self._insert_var("{now}"))
        var_layout.addWidget(self.var_now_btn)
        
        var_layout.addStretch()
        editor_layout.addLayout(var_layout)
        
        editor_group.setLayout(editor_layout)
        right_layout.addWidget(editor_group)
        
        # 输出设置
        options_group = QGroupBox("⚙️ 输出设置")
        options_layout = QHBoxLayout()
        
        options_layout.addWidget(QLabel("风格:"))
        self.style_combo = QComboBox()
        self.style_combo.addItems(["简洁", "标准", "详细"])
        options_layout.addWidget(self.style_combo)
        
        options_layout.addWidget(QLabel("长度:"))
        self.length_combo = QComboBox()
        self.length_combo.addItems(["短", "中", "长"])
        options_layout.addWidget(self.length_combo)
        
        options_layout.addWidget(QLabel("语言风格:"))
        self.language_style_combo = QComboBox()
        self.language_style_combo.addItems(["正式", "随意", "学术"])
        options_layout.addWidget(self.language_style_combo)
        
        options_group.setLayout(options_layout)
        right_layout.addWidget(options_group)
        
        # 按钮
        btn_layout = QHBoxLayout()
        
        self.reset_btn = QPushButton("↩️ 重置")
        self.reset_btn.clicked.connect(self._reset_template)
        btn_layout.addWidget(self.reset_btn)
        
        self.save_template_btn = QPushButton("💾 保存为模板")
        self.save_template_btn.clicked.connect(self._save_template)
        btn_layout.addWidget(self.save_template_btn)
        
        self.use_btn = QPushButton("✅ 使用此提示词")
        self.use_btn.clicked.connect(self._use_and_close)
        btn_layout.addWidget(self.use_btn)
        
        right_layout.addLayout(btn_layout)
        
        right_panel.setLayout(right_layout)
        layout.addWidget(right_panel, stretch=2)
        
        self.setLayout(layout)
        self._load_templates()
    
    def _load_templates(self):
        self.template_list.setRowCount(0)
        templates = self.template_manager.list_templates()
        
        for template in templates:
            row = self.template_list.rowCount()
            self.template_list.insertRow(row)
            
            # 星标
            star_item = QTableWidgetItem("⭐" * template.rating)
            star_item.setTextAlignment(Qt.AlignCenter)
            self.template_list.setItem(row, 0, star_item)
            
            # 名称
            name_item = QTableWidgetItem(template.name)
            name_item.setData(Qt.UserRole, template)
            self.template_list.setItem(row, 1, name_item)
    
    def _on_template_selected(self, item):
        if not item:
            return
        
        # 获取模板对象
        if item.column() == 1:
            template_item = item
        else:
            template_item = self.template_list.item(item.row(), 1)
        
        if not template_item:
            return
        
        self.current_template = template_item.data(Qt.UserRole)
        if not self.current_template:
            return
        
        # 更新UI
        self.template_name_label.setText(self.current_template.name)
        self.template_desc_label.setText(self.current_template.description)
        self.template_lang_label.setText("中文" if self.current_template.language.value == "zh" else "English")
        self.template_types_label.setText(", ".join(self.current_template.doc_types) or "全部")
        self.prompt_edit.setPlainText(self.current_template.content)
        
        # 加载设置
        style_map = {"concise": 0, "standard": 1, "detailed": 2}
        length_map = {"short": 0, "medium": 1, "long": 2}
        lang_style_map = {"formal": 0, "casual": 1, "academic": 2}
        
        saved_style = self.config.get("prompt.style", "standard")
        saved_length = self.config.get("prompt.length", "medium")
        saved_lang_style = self.config.get("prompt.language_style", "casual")
        
        self.style_combo.setCurrentIndex(style_map.get(saved_style, 1))
        self.length_combo.setCurrentIndex(length_map.get(saved_length, 1))
        self.language_style_combo.setCurrentIndex(lang_style_map.get(saved_lang_style, 1))
    
    def _insert_var(self, var_text):
        cursor = self.prompt_edit.textCursor()
        cursor.insertText(var_text)
        self.prompt_edit.setTextCursor(cursor)
    
    def _reset_template(self):
        if self.current_template:
            self.prompt_edit.setPlainText(self.current_template.content)
    
    def _save_template(self):
        try:
            from prompt.templates import Language
            template_name, ok = QInputDialog.getText(self, "保存模板", "模板名称:")
            if not ok or not template_name:
                return
            
            new_template = PromptTemplate(
                id=f"custom_{template_name}",
                name=template_name,
                description="用户自定义模板",
                content=self.prompt_edit.toPlainText(),
                doc_types=[],
                rating=3,
                language=Language.ZH,
                is_custom=True
            )
            
            if self.template_manager.add_custom_template(new_template):
                QMessageBox.information(self, "成功", "✅ 模板保存成功！")
                self._load_templates()
            else:
                QMessageBox.warning(self, "提示", "❌ 模板ID已存在！")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"❌ 保存失败: {str(e)}")
    
    def _use_and_close(self):
        if self.current_template:
            self.config.set("prompt.default_template", self.current_template.id)
            style_map = ["concise", "standard", "detailed"]
            length_map = ["short", "medium", "long"]
            lang_style_map = ["formal", "casual", "academic"]
            
            self.config.set("prompt.style", style_map[self.style_combo.currentIndex()])
            self.config.set("prompt.length", length_map[self.length_combo.currentIndex()])
            self.config.set("prompt.language_style", lang_style_map[self.language_style_combo.currentIndex()])
            
            self.accept()
        else:
            QMessageBox.warning(self, "提示", "请先选择一个模板！")


class CostCenterDialog(QDialog):
    """成本中心对话框"""
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        self.tracker = CostTracker()
        self.analyzer = CostAnalyzer()
        self.budget_manager = BudgetManager()
        self.setWindowTitle("💰 成本中心")
        self.setMinimumWidth(800)
        self.setMinimumHeight(600)
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        
        # 顶部预算概览
        overview_group = QGroupBox("📊 预算概览")
        overview_layout = QHBoxLayout()
        
        # 每日预算
        self.daily_widget = QWidget()
        self.daily_widget.setStyleSheet("background: #f0fdf4; border-radius: 8px; padding: 16px;")
        daily_layout = QVBoxLayout()
        daily_layout.addWidget(QLabel("今日使用"))
        self.daily_used_label = QLabel("¥ 0.00")
        self.daily_used_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #16a34a;")
        daily_layout.addWidget(self.daily_used_label)
        self.daily_progress = QProgressBar()
        daily_layout.addWidget(self.daily_progress)
        self.daily_status_label = QLabel("-")
        daily_layout.addWidget(self.daily_status_label)
        self.daily_widget.setLayout(daily_layout)
        overview_layout.addWidget(self.daily_widget)
        
        # 每月预算
        self.monthly_widget = QWidget()
        self.monthly_widget.setStyleSheet("background: #f0f9ff; border-radius: 8px; padding: 16px;")
        monthly_layout = QVBoxLayout()
        monthly_layout.addWidget(QLabel("本月使用"))
        self.monthly_used_label = QLabel("¥ 0.00")
        self.monthly_used_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #0284c7;")
        monthly_layout.addWidget(self.monthly_used_label)
        self.monthly_progress = QProgressBar()
        monthly_layout.addWidget(self.monthly_progress)
        self.monthly_status_label = QLabel("-")
        monthly_layout.addWidget(self.monthly_status_label)
        self.monthly_widget.setLayout(monthly_layout)
        overview_layout.addWidget(self.monthly_widget)
        
        overview_group.setLayout(overview_layout)
        layout.addWidget(overview_group)
        
        # 标签页
        tabs = QTabWidget()
        
        # 使用统计
        stats_tab = QWidget()
        stats_layout = QVBoxLayout()
        
        self.stats_table = QTableWidget()
        self.stats_table.setColumnCount(4)
        self.stats_table.setHorizontalHeaderLabels(["时间", "提供商", "模型", "费用"])
        stats_layout.addWidget(self.stats_table)
        
        # 汇总信息
        summary_group = QGroupBox("📈 汇总")
        summary_layout = QHBoxLayout()
        self.total_cost_label = QLabel("总费用: ¥ 0.00")
        self.total_tokens_label = QLabel("总Token: 0")
        self.total_count_label = QLabel("总次数: 0")
        summary_layout.addWidget(self.total_cost_label)
        summary_layout.addWidget(self.total_tokens_label)
        summary_layout.addWidget(self.total_count_label)
        summary_group.setLayout(summary_layout)
        stats_layout.addWidget(summary_group)
        
        stats_tab.setLayout(stats_layout)
        tabs.addTab(stats_tab, "📊 使用统计")
        
        # 预算设置
        budget_tab = QWidget()
        budget_layout = QFormLayout()
        
        self.daily_budget_spin = QSpinBox()
        self.daily_budget_spin.setRange(1, 10000)
        self.daily_budget_spin.setSingleStep(10)
        self.daily_budget_spin.setValue(int(self.config.get("cost.daily_budget", 10.0)))
        budget_layout.addRow("每日预算 (¥):", self.daily_budget_spin)
        
        self.monthly_budget_spin = QSpinBox()
        self.monthly_budget_spin.setRange(10, 100000)
        self.monthly_budget_spin.setSingleStep(100)
        self.monthly_budget_spin.setValue(int(self.config.get("cost.monthly_budget", 100.0)))
        budget_layout.addRow("每月预算 (¥):", self.monthly_budget_spin)
        
        self.warning_threshold_spin = QSpinBox()
        self.warning_threshold_spin.setRange(10, 99)
        self.warning_threshold_spin.setValue(int(self.config.get("cost.warning_threshold", 80.0)))
        budget_layout.addRow("警告阈值 (%):", self.warning_threshold_spin)
        
        self.pause_on_over_check = QCheckBox("超预算时暂停")
        self.pause_on_over_check.setChecked(self.config.get("cost.pause_on_over", True))
        budget_layout.addRow("", self.pause_on_over_check)
        
        save_budget_btn = QPushButton("💾 保存预算设置")
        save_budget_btn.clicked.connect(self._save_budget_settings)
        budget_layout.addRow("", save_budget_btn)
        
        budget_tab.setLayout(budget_layout)
        tabs.addTab(budget_tab, "⚙️ 预算设置")
        
        # 模型价格
        price_tab = QWidget()
        price_layout = QVBoxLayout()
        
        self.price_table = QTableWidget()
        self.price_table.setColumnCount(4)
        self.price_table.setHorizontalHeaderLabels(["提供商", "模型", "输入(¥/1k)", "输出(¥/1k)"])
        price_layout.addWidget(self.price_table)
        
        price_tab.setLayout(price_layout)
        tabs.addTab(price_tab, "💲 模型价格")
        
        # 成本分析仪表板
        from db import HistoryManager
        dashboard_tab = QWidget()
        dashboard_layout = QVBoxLayout()
        
        self.cost_dashboard = CostDashboard(self.config, self.tracker, HistoryManager())
        dashboard_layout.addWidget(self.cost_dashboard)
        
        dashboard_tab.setLayout(dashboard_layout)
        tabs.addTab(dashboard_tab, "📊 分析仪表板")
        
        layout.addWidget(tabs)
        
        # 关闭按钮
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
        self.setLayout(layout)
        self._load_data()
    
    def _load_data(self):
        # 加载预算状态
        daily_status, daily_used, daily_budget = self.budget_manager.get_daily_status()
        monthly_status, monthly_used, monthly_budget = self.budget_manager.get_monthly_status()
        
        self.daily_used_label.setText(f"¥ {daily_used:.2f}")
        self.monthly_used_label.setText(f"¥ {monthly_used:.2f}")
        
        daily_percent = int((daily_used / daily_budget) * 100) if daily_budget > 0 else 0
        monthly_percent = int((monthly_used / monthly_budget) * 100) if monthly_budget > 0 else 0
        
        self.daily_progress.setValue(min(daily_percent, 100))
        self.monthly_progress.setValue(min(monthly_percent, 100))
        
        status_map = {
            "ok": "✅ 正常",
            "warning": "⚠️ 接近上限",
            "exceeded": "❌ 已超预算"
        }
        self.daily_status_label.setText(f"{status_map[daily_status.value]} / ¥{daily_budget:.2f}")
        self.monthly_status_label.setText(f"{status_map[monthly_status.value]} / ¥{monthly_budget:.2f}")
        
        # 加载记录
        records = self.tracker.get_recent_records(50)
        self.stats_table.setRowCount(len(records))
        
        total_cost = 0.0
        total_tokens = 0
        
        for i, record in enumerate(records):
            self.stats_table.setItem(i, 0, QTableWidgetItem(record.timestamp.strftime("%Y-%m-%d %H:%M")))
            self.stats_table.setItem(i, 1, QTableWidgetItem(record.provider))
            self.stats_table.setItem(i, 2, QTableWidgetItem(record.model))
            self.stats_table.setItem(i, 3, QTableWidgetItem(f"¥{record.cost:.4f}"))
            total_cost += record.cost
            total_tokens += record.input_tokens + record.output_tokens
        
        self.total_cost_label.setText(f"总费用: ¥{total_cost:.2f}")
        self.total_tokens_label.setText(f"总Token: {total_tokens}")
        self.total_count_label.setText(f"总次数: {len(records)}")
        
        # 加载价格
        calculator = CostCalculator()
        providers = ["silicon", "openai", "ollama"]
        price_data = []
        
        for provider in providers:
            models = calculator.pricing.get(provider, {})
            for model, price in models.items():
                price_data.append((provider, model, price.get("input", 0.0), price.get("output", 0.0)))
        
        self.price_table.setRowCount(len(price_data))
        for i, (provider, model, input_price, output_price) in enumerate(price_data):
            self.price_table.setItem(i, 0, QTableWidgetItem(provider))
            self.price_table.setItem(i, 1, QTableWidgetItem(model))
            self.price_table.setItem(i, 2, QTableWidgetItem(f"¥{input_price:.4f}"))
            self.price_table.setItem(i, 3, QTableWidgetItem(f"¥{output_price:.4f}"))
    
    def _save_budget_settings(self):
        self.config.set("cost.daily_budget", float(self.daily_budget_spin.value()))
        self.config.set("cost.monthly_budget", float(self.monthly_budget_spin.value()))
        self.config.set("cost.warning_threshold", float(self.warning_threshold_spin.value()))
        self.config.set("cost.pause_on_over", self.pause_on_over_check.isChecked())
        
        self.budget_manager.update_config(
            daily_budget=float(self.daily_budget_spin.value()),
            monthly_budget=float(self.monthly_budget_spin.value()),
            warning_threshold=float(self.warning_threshold_spin.value()),
            pause_on_over=self.pause_on_over_check.isChecked()
        )
        
        QMessageBox.information(self, "成功", "✅ 预算设置已保存！")
        self._load_data()


class HistoryViewerDialog(QDialog):
    """历史记录查看器"""
    def __init__(self, config: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config
        self.history_manager = HistoryManager()
        self.setWindowTitle("📜 处理历史")
        self.setMinimumWidth(1000)
        self.setMinimumHeight(700)
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        
        # 工具栏
        toolbar_layout = QHBoxLayout()
        
        self.status_combo = QComboBox()
        self.status_combo.addItems(["全部", "成功", "失败"])
        self.status_combo.currentIndexChanged.connect(self._load_records)
        toolbar_layout.addWidget(QLabel("状态:"))
        toolbar_layout.addWidget(self.status_combo)
        
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 搜索文件名...")
        self.search_edit.textChanged.connect(self._load_records)
        toolbar_layout.addWidget(self.search_edit)
        
        toolbar_layout.addStretch()
        
        self.refresh_btn = QPushButton("🔄 刷新")
        self.refresh_btn.clicked.connect(self._load_records)
        toolbar_layout.addWidget(self.refresh_btn)
        
        self.reprocess_btn = QPushButton("🔄 重新处理")
        self.reprocess_btn.clicked.connect(self._reprocess_selected)
        toolbar_layout.addWidget(self.reprocess_btn)
        
        self.export_btn = QPushButton("📤 导出")
        self.export_btn.clicked.connect(self._export_records)
        toolbar_layout.addWidget(self.export_btn)
        
        self.delete_btn = QPushButton("🗑️ 删除选中")
        self.delete_btn.clicked.connect(self._delete_selected)
        toolbar_layout.addWidget(self.delete_btn)
        
        self.clear_btn = QPushButton("🗑️ 清空历史")
        self.clear_btn.clicked.connect(self._clear_history)
        toolbar_layout.addWidget(self.clear_btn)
        
        layout.addLayout(toolbar_layout)
        
        # 标签页
        tabs = QTabWidget()
        
        # 记录列表
        history_tab = QWidget()
        history_layout = QVBoxLayout()
        
        # 表格
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels(["☑️", "ID", "文件名", "类型", "状态", "Token", "提供商/模型", "时间"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.table.doubleClicked.connect(self._show_record_detail)
        history_layout.addWidget(self.table)
        
        # 统计信息
        stats_group = QGroupBox("📈 统计")
        stats_layout = QHBoxLayout()
        
        self.total_label = QLabel("总记录: 0")
        stats_layout.addWidget(self.total_label)
        
        self.success_label = QLabel("成功: 0")
        stats_layout.addWidget(self.success_label)
        
        self.failed_label = QLabel("失败: 0")
        stats_layout.addWidget(self.failed_label)
        
        self.tokens_label = QLabel("总Token: 0")
        stats_layout.addWidget(self.tokens_label)
        
        stats_group.setLayout(stats_layout)
        history_layout.addWidget(stats_group)
        
        history_tab.setLayout(history_layout)
        tabs.addTab(history_tab, "📋 历史记录")
        
        # 统计仪表板
        stats_tab = QWidget()
        stats_layout = QVBoxLayout()
        
        self.stats_dashboard = StatsDashboard(self.config, self.history_manager)
        stats_layout.addWidget(self.stats_dashboard)
        
        stats_tab.setLayout(stats_layout)
        tabs.addTab(stats_tab, "📊 统计分析")
        
        layout.addWidget(tabs)
        
        # 关闭按钮
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
        self.setLayout(layout)
        self._load_records()
    
    def _load_records(self):
        status_filter = None
        status_text = self.status_combo.currentText()
        if status_text == "成功":
            status_filter = "completed"
        elif status_text == "失败":
            status_filter = "failed"
        
        search_text = self.search_edit.text().strip()
        
        records = self.history_manager.list_records(status_filter, 200)
        
        # 应用搜索过滤
        if search_text:
            records = [
                r for r in records 
                if search_text.lower() in r.file_name.lower()
            ]
        
        self.table.setRowCount(len(records))
        
        success_count = 0
        failed_count = 0
        total_tokens = 0
        
        for row, record in enumerate(records):
            checkbox = QCheckBox()
            self.table.setCellWidget(row, 0, checkbox)
            
            self.table.setItem(row, 1, QTableWidgetItem(str(record.id)))
            self.table.setItem(row, 2, QTableWidgetItem(record.file_name))
            self.table.setItem(row, 3, QTableWidgetItem(record.file_type.upper()))
            
            status_text = "✅ 成功" if record.status == "completed" else "❌ 失败" if record.status == "failed" else "⏭️"
            self.table.setItem(row, 4, QTableWidgetItem(status_text))
            
            self.table.setItem(row, 5, QTableWidgetItem(str(record.token_usage)))
            
            model_text = f"{record.provider or '-'}/{record.model or '-'}"
            self.table.setItem(row, 6, QTableWidgetItem(model_text))
            
            # 处理时间显示 - 支持字符串和datetime对象
            time_text = "-"
            if record.created_at:
                if hasattr(record.created_at, 'strftime'):
                    time_text = record.created_at.strftime("%Y-%m-%d %H:%M")
                elif isinstance(record.created_at, str):
                    if " " in record.created_at:
                        time_text = record.created_at[:16]  # 取前16位: YYYY-MM-DD HH:MM
                    elif "T" in record.created_at:
                        time_text = record.created_at.replace("T", " ")[:16]
                    else:
                        time_text = record.created_at
            
            self.table.setItem(row, 7, QTableWidgetItem(time_text))
            
            if record.status == "completed":
                success_count += 1
            elif record.status == "failed":
                failed_count += 1
            total_tokens += record.token_usage
        
        self.total_label.setText(f"总记录: {len(records)}")
        self.success_label.setText(f"成功: {success_count}")
        self.failed_label.setText(f"失败: {failed_count}")
        self.tokens_label.setText(f"总Token: {total_tokens}")
    
    def _show_record_detail(self, index):
        row = index.row()
        record_id = int(self.table.item(row, 1).text())
        record = self.history_manager.get_record(record_id)
        
        if not record:
            return
        
        detail_text = f"文件: {record.file_path}\n"
        detail_text += f"类型: {record.file_type}\n"
        detail_text += f"状态: {record.status}\n"
        if record.error_message:
            detail_text += f"错误: {record.error_message}\n"
        detail_text += f"Token: {record.token_usage}\n"
        detail_text += f"模型: {record.provider}/{record.model}\n"
        if record.summary:
            detail_text += f"\n--- 总结 ---\n{record.summary}"
        
        QMessageBox.information(self, "记录详情", detail_text)
    
    def _reprocess_selected(self):
        selected_ids = []
        for row in range(self.table.rowCount()):
            checkbox = self.table.cellWidget(row, 0)
            if checkbox and checkbox.isChecked():
                record_id = int(self.table.item(row, 1).text())
                selected_ids.append(record_id)
        
        if not selected_ids:
            QMessageBox.warning(self, "提示", "请先选择要重新处理的记录！")
            return
        
        reply = QMessageBox.question(
            self,
            "确认",
            f"确定要重新处理 {len(selected_ids)} 条记录吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            QMessageBox.information(self, "提示", "已选择！请返回主窗口重新添加文件处理。")
            self.accept()
    
    def _export_records(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "导出历史",
            "",
            "JSON (*.json);;CSV (*.csv)"
        )
        
        if not file_path:
            return
        
        try:
            records = self.history_manager.list_records(limit=1000)
            
            if file_path.endswith(".json"):
                import json
                data = [
                    {
                        "id": r.id,
                        "file_path": r.file_path,
                        "file_name": r.file_name,
                        "file_type": r.file_type,
                        "status": r.status,
                        "summary": r.summary,
                        "error_message": r.error_message,
                        "token_usage": r.token_usage,
                        "model": r.model,
                        "provider": r.provider,
                        "created_at": r.created_at.isoformat() if r.created_at else None
                    }
                    for r in records
                ]
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
            else:
                import csv
                with open(file_path, "w", encoding="utf-8-sig", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(["ID", "文件名", "类型", "状态", "Token", "模型", "时间"])
                    for r in records:
                        writer.writerow([
                            r.id, r.file_name, r.file_type, r.status, r.token_usage,
                            f"{r.provider or '-'}/{r.model or '-'}",
                            r.created_at.isoformat() if r.created_at else ""
                        ])
            
            QMessageBox.information(self, "成功", f"✅ 已导出 {len(records)} 条记录！")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"❌ 导出失败: {str(e)}")
    
    def _delete_selected(self):
        selected_ids = []
        for row in range(self.table.rowCount()):
            checkbox = self.table.cellWidget(row, 0)
            if checkbox and checkbox.isChecked():
                record_id = int(self.table.item(row, 1).text())
                selected_ids.append(record_id)
        
        if not selected_ids:
            QMessageBox.warning(self, "提示", "请先选择要删除的记录！")
            return
        
        reply = QMessageBox.question(
            self,
            "确认",
            f"确定要删除 {len(selected_ids)} 条记录吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            for record_id in selected_ids:
                self.history_manager.delete_record(record_id)
            QMessageBox.information(self, "成功", f"✅ 已删除 {len(selected_ids)} 条记录！")
            self._load_records()
    
    def _clear_history(self):
        reply = QMessageBox.question(
            self,
            "确认",
            "确定要清空全部历史记录吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            count = self.history_manager.delete_all_records()
            QMessageBox.information(self, "成功", f"✅ 已清空 {count} 条记录！")
            self._load_records()


class DocSummarizerContent(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = ConfigManager()

        from appearance import AppearanceManager
        self.appearance_manager = AppearanceManager()

        self.processor = DocumentProcessor(self.config)
        self.concurrent_processor: Optional[ConcurrentProcessor] = None
        self.files: List[FileItem] = []
        self.is_processing = False

        self._init_ui()

    def cleanup(self):
        try:
            log_manager = get_log_manager()
            log_manager.disable_gui_handler()
        except Exception:
            pass

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        toolbar_layout = QHBoxLayout()
        
        self.add_folder_btn = QPushButton("📁 添加文件夹")
        self.add_folder_btn.clicked.connect(self._add_folder)
        toolbar_layout.addWidget(self.add_folder_btn)

        self.add_files_btn = QPushButton("📄 添加文件")
        self.add_files_btn.clicked.connect(self._add_files)
        toolbar_layout.addWidget(self.add_files_btn)

        self.clear_btn = QPushButton("🗑️ 清空")
        self.clear_btn.clicked.connect(self._clear_list)
        toolbar_layout.addWidget(self.clear_btn)

        toolbar_layout.addStretch()

        self.logs_btn = QPushButton("📋 日志")
        self.logs_btn.clicked.connect(self._show_logs)
        toolbar_layout.addWidget(self.logs_btn)

        self.prompt_btn = QPushButton("🎨 提示词")
        self.prompt_btn.clicked.connect(self._show_prompt_optimizer)
        toolbar_layout.addWidget(self.prompt_btn)

        self.cost_btn = QPushButton("💰 成本")
        self.cost_btn.clicked.connect(self._show_cost_center)
        toolbar_layout.addWidget(self.cost_btn)

        self.history_btn = QPushButton("📜 历史")
        self.history_btn.clicked.connect(self._show_history_viewer)
        toolbar_layout.addWidget(self.history_btn)

        self.appearance_btn = QPushButton("🎨 外观")
        self.appearance_btn.clicked.connect(self._show_appearance_settings)
        toolbar_layout.addWidget(self.appearance_btn)

        self.settings_btn = QPushButton("⚙️ 配置")
        self.settings_btn.clicked.connect(self._show_settings)
        toolbar_layout.addWidget(self.settings_btn)

        main_layout.addLayout(toolbar_layout)

        # 创建QSplitter用于动态调整文件表格和提示词框的尺寸
        self.splitter = QSplitter(Qt.Vertical)
        self.splitter.setChildrenCollapsible(False)
        
        # 文件表格
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["☑️", "文件名", "类型", "状态", "备注"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.table.setMinimumHeight(150)
        
        # 创建文件表格容器
        table_container = QWidget()
        table_layout = QVBoxLayout(table_container)
        table_layout.setContentsMargins(0, 0, 0, 0)
        table_layout.addWidget(self.table)
        
        # 提示词输入区域
        prompt_group = QGroupBox("提示词")
        prompt_layout = QVBoxLayout(prompt_group)
        
        # 提示词编辑框（使用普通QTextEdit，由QSplitter控制尺寸）
        self.prompt_edit = QTextEdit()
        self.prompt_edit.setMinimumHeight(80)
        self._load_default_prompt()
        prompt_layout.addWidget(self.prompt_edit)
        
        # 保存原始提示词用于重置
        self.original_prompt = self.prompt_edit.toPlainText()
        
        # 提示词操作按钮
        prompt_btn_layout = QHBoxLayout()
        
        self.template_btn = QPushButton("🎨 模板")
        self.template_btn.clicked.connect(self._show_prompt_optimizer)
        prompt_btn_layout.addWidget(self.template_btn)
        
        self.optimize_btn = QPushButton("✨ 优化")
        self.optimize_btn.clicked.connect(self._optimize_prompt)
        self.optimize_btn.setEnabled(False)
        prompt_btn_layout.addWidget(self.optimize_btn)
        
        self.reset_btn = QPushButton("↩️ 重置")
        self.reset_btn.clicked.connect(self._reset_prompt)
        prompt_btn_layout.addWidget(self.reset_btn)
        
        prompt_btn_layout.addStretch()
        prompt_layout.addLayout(prompt_btn_layout)
        
        # 绑定输入变化事件
        self.prompt_edit.textChanged.connect(self._on_prompt_changed)
        
        # 将两个组件添加到splitter
        self.splitter.addWidget(table_container)
        self.splitter.addWidget(prompt_group)
        
        # 设置初始比例（文件表格占70%，提示词占30%）
        self._load_splitter_state()
        
        # 监听splitter尺寸变化，保存用户偏好
        self.splitter.splitterMoved.connect(self._save_splitter_state)
        
        main_layout.addWidget(self.splitter)
        
        output_format_group = QGroupBox("输出格式")
        output_format_layout = QHBoxLayout()
        
        self.format_combo = QComboBox()
        self.format_combo.addItem("🌐 HTML+MathJax公式渲染 (.html)", "html")
        self.format_combo.addItem("📄 纯文本格式 (.txt)", "txt")
        self.format_combo.addItem("📝 Markdown格式 (.md)", "markdown")
        
        # 动态添加新格式
        try:
            from output_generators import get_output_formats
            formats = get_output_formats()
            for fmt_id, fmt_info in formats.items():
                if fmt_id not in ["html", "txt", "markdown"]:
                    name = fmt_info["name"]
                    ext = fmt_info["extension"]
                    self.format_combo.addItem(f"📄 {name} ({ext})", fmt_id)
        except Exception as e:
            logger.debug(f"加载额外输出格式失败: {e}")
        
        self.format_combo.setToolTip("选择输出文件格式，HTML支持专业公式渲染")
        output_format_layout.addWidget(QLabel("格式:"))
        output_format_layout.addWidget(self.format_combo)
        
        self.save_individual_check = QCheckBox("同时保存单个文件")
        self.save_individual_check.setToolTip("勾选后除了汇总文件外，还会为每个文件单独生成总结文件")
        output_format_layout.addWidget(self.save_individual_check)
        
        self.preview_check = QCheckBox("处理后预览")
        self.preview_check.setChecked(True)
        self.preview_check.setToolTip("勾选后在处理完成后自动打开生成的文件")
        self.format_combo.currentIndexChanged.connect(self._on_format_changed)
        output_format_layout.addWidget(self.preview_check)
        
        output_format_layout.addStretch()
        output_format_group.setLayout(output_format_layout)
        main_layout.addWidget(output_format_group)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)

        self.status_label = QLabel("就绪")
        main_layout.addWidget(self.status_label)

        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("▶️ 开始处理")
        self.start_btn.setMinimumHeight(45)
        self.start_btn.setStyleSheet("font-size: 14px; font-weight: bold;")
        self.start_btn.clicked.connect(self._start_processing)
        btn_layout.addWidget(self.start_btn)

        self.stop_btn = QPushButton("⏹️ 停止")
        self.stop_btn.setEnabled(False)
        btn_layout.addWidget(self.stop_btn)

        main_layout.addLayout(btn_layout)

        self._check_api_config()

    def _load_default_prompt(self):
        default_prompts = self.config.get("prompt.default_by_type", {})
        self.prompt_edit.setPlainText(default_prompts.get("pptx", ""))

    def _check_api_config(self):
        provider = self.config.get("api.provider", "silicon")
        api_key = self.config.get_api_key(provider)
        
        if not api_key:
            QMessageBox.information(
                self, 
                "欢迎使用", 
                "👋 欢迎！请先点击「⚙️ 配置」设置API\n\n推荐：使用硅基流动，更稳定可靠"
            )
            self._show_settings()

    def _add_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "选择文件夹")
        if folder:
            folder_path = Path(folder)
            new_files = self.processor.scan_files(folder_path)
            self.files.extend(new_files)
            self._refresh_table()

    def _add_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "选择文件",
            "",
            "支持的文件 (*.pptx *.ppt *.docx *.doc *.pdf *.txt *.md);;所有文件 (*.*)"
        )
        if files:
            for file_path in files:
                path = Path(file_path)
                new_files = self.processor.scan_files(path)
                self.files.extend(new_files)
            self._refresh_table()

    def _clear_list(self):
        self.files = []
        self._refresh_table()

    def _refresh_table(self):
        self.table.setRowCount(len(self.files))
        for row, file_item in enumerate(self.files):
            checkbox = QCheckBox()
            checkbox.setChecked(True)
            self.table.setCellWidget(row, 0, checkbox)
            self.table.setItem(row, 1, QTableWidgetItem(file_item.path.name))
            self.table.setItem(row, 2, QTableWidgetItem(file_item.file_type.value.upper()))
            self.table.setItem(row, 3, QTableWidgetItem(get_status_display(file_item.status.value)))
            self.table.setItem(row, 4, QTableWidgetItem(file_item.error_message or ""))

    def _show_settings(self):
        dialog = SettingsDialog(self.config, self)
        if dialog.exec_():
            self._load_default_prompt()

    def _show_logs(self):
        """显示日志查看器"""
        try:
            log_manager = get_log_manager()
            dialog = LogViewerDialog(log_manager, self)
            dialog.exec_()
        except Exception as e:
            logger.error(f"打开日志查看器失败: {e}", exc_info=True)
            QMessageBox.warning(self, "提示", f"日志查看器暂时不可用: {str(e)}")
    
    def _show_prompt_optimizer(self):
        """显示提示词优化器"""
        try:
            dialog = PromptOptimizerDialog(self.config, self)
            if dialog.exec_():
                # 获取选择的模板并更新主界面提示词输入框
                if dialog.current_template:
                    # 加载模板内容到主界面提示词输入框
                    self.prompt_edit.setPlainText(dialog.current_template.content)
                    QMessageBox.information(self, "提示", f"✅ 已使用提示词模板：{dialog.current_template.name}")
        except Exception as e:
            logger.error(f"打开提示词优化器失败: {e}", exc_info=True)
            QMessageBox.warning(self, "提示", f"提示词优化器暂时不可用: {str(e)}")
    
    def _show_cost_center(self):
        """显示成本中心"""
        try:
            dialog = CostCenterDialog(self.config, self)
            dialog.exec_()
        except Exception as e:
            logger.error(f"打开成本中心失败: {e}", exc_info=True)
            QMessageBox.warning(self, "提示", f"成本中心暂时不可用: {str(e)}")
    
    def _show_history_viewer(self):
        """显示历史记录"""
        try:
            dialog = HistoryViewerDialog(self.config, self)
            dialog.exec_()
        except Exception as e:
            logger.error(f"打开历史记录失败: {e}", exc_info=True)
            QMessageBox.warning(self, "提示", f"历史记录暂时不可用: {str(e)}")
    
    def _apply_appearance(self):
        """应用外观设置"""
        try:
            qss = self.appearance_manager.apply_config()
            self.setStyleSheet(qss)
            logger.info("外观设置已应用")
        except Exception as e:
            logger.error(f"应用外观设置失败: {e}", exc_info=True)
    
    def _show_appearance_settings(self):
        """显示外观设置"""
        try:
            dialog = AppearanceSettingsDialog(self.appearance_manager.config, self)
            dialog.theme_changed.connect(self._on_theme_changed)
            dialog.settings_applied.connect(self._on_settings_applied)
            if dialog.exec_():
                # 重新应用外观设置
                self._apply_appearance()
        except Exception as e:
            logger.error(f"打开外观设置失败: {e}", exc_info=True)
            QMessageBox.warning(self, "提示", f"外观设置暂时不可用: {str(e)}")
    
    def _on_theme_changed(self, theme_id: str):
        """主题变化事件"""
        try:
            if self.appearance_manager.set_theme(theme_id):
                self._apply_appearance()
                logger.info(f"主题已切换为: {theme_id}")
        except Exception as e:
            logger.error(f"切换主题失败: {e}", exc_info=True)
    
    def _on_settings_applied(self):
        """设置应用事件"""
        try:
            # 更新外观管理器配置
            self.appearance_manager.config.__dict__.update(
                self.appearance_manager.config.__dict__
            )
            self.appearance_manager.save_config()
            self._apply_appearance()
            logger.info("外观设置已应用")
        except Exception as e:
            logger.error(f"应用设置失败: {e}", exc_info=True)
    
    def _on_prompt_changed(self):
        """提示词输入变化处理"""
        has_content = len(self.prompt_edit.toPlainText().strip()) > 0
        self.optimize_btn.setEnabled(has_content)
    
    def _reset_prompt(self):
        """重置提示词为默认值"""
        self.prompt_edit.setPlainText(self.original_prompt)
        logger.info("提示词已重置")
    
    def _optimize_prompt(self):
        """优化提示词"""
        original_prompt = self.prompt_edit.toPlainText().strip()
        if not original_prompt:
            QMessageBox.warning(self, "提示", "请先输入提示词内容！")
            return
        
        # 检查API配置
        provider = self.config.get("api.provider", "silicon")
        api_key = self.config.get_api_key(provider)
        if not api_key:
            QMessageBox.warning(self, "提示", "请先配置API Key！")
            self._show_settings()
            return
        
        # 显示确认对话框
        reply = QMessageBox.question(
            self,
            "确认优化",
            f"确定要优化当前提示词吗？\n\n这将消耗少量Token用于优化。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return
        
        # 显示加载状态
        self.optimize_btn.setEnabled(False)
        self.template_btn.setEnabled(False)
        self.reset_btn.setEnabled(False)
        self.status_label.setText("正在优化提示词...")
        
        # 创建信号对象用于线程间通信
        signals = WorkerSignals()
        signals.prompt_optimized.connect(self._update_prompt)
        signals.prompt_error.connect(self._show_optimize_error)
        
        # 在后台线程执行优化
        from threading import Thread
        
        def run_optimize():
            try:
                # 创建LLM客户端
                base_url = self.config.get(f"api.{provider}.base_url", "")
                model = self.config.get(f"api.{provider}.model", "")
                temperature = self.config.get(f"api.{provider}.temperature", 0.7)
                max_tokens = self.config.get(f"api.{provider}.max_tokens", 16000)

                llm_client = LLMClient(
                    base_url=base_url,
                    api_key=api_key,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                
                # 调用优化接口
                optimized, tokens = llm_client.optimize_prompt(original_prompt)
                
                # 通过信号更新UI（线程安全）
                signals.prompt_optimized.emit(optimized, tokens)
            except Exception as e:
                # 通过信号显示错误（线程安全）
                signals.prompt_error.emit(str(e))
        
        thread = Thread(target=run_optimize)
        thread.start()
    
    def _update_prompt(self, optimized_prompt: str, tokens_used: int):
        """更新提示词输入框"""
        self.prompt_edit.setPlainText(optimized_prompt)
        self.status_label.setText(f"提示词优化完成！消耗Token: {tokens_used}")
        self.optimize_btn.setEnabled(True)
        self.template_btn.setEnabled(True)
        self.reset_btn.setEnabled(True)
        QMessageBox.information(self, "成功", f"✅ 提示词优化完成！\n\n消耗Token: {tokens_used}")
    
    def _show_optimize_error(self, error_msg: str):
        """显示优化错误"""
        self.status_label.setText("提示词优化失败")
        self.optimize_btn.setEnabled(True)
        self.template_btn.setEnabled(True)
        self.reset_btn.setEnabled(True)
        user_message = get_user_friendly_message(Exception(error_msg))
        QMessageBox.error(self, "错误", f"优化失败: {user_message}")
    
    def _on_format_changed(self, index: int):
        """格式选择变化处理"""
        format_type = self.format_combo.currentData()
        # 只有HTML格式支持预览
        if format_type == "html":
            self.preview_check.setEnabled(True)
            self.preview_check.setToolTip("勾选后在处理完成后自动在浏览器中预览HTML")
        else:
            self.preview_check.setEnabled(False)
            self.preview_check.setChecked(False)
            self.preview_check.setToolTip(f"{format_type.upper()}格式暂不支持预览")
    
    def _load_splitter_state(self):
        """加载保存的splitter状态"""
        try:
            import json
            import os
            
            config_path = os.path.expanduser("~/.doc_summarizer_config.json")
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    if "splitter_sizes" in config:
                        sizes = config["splitter_sizes"]
                        if isinstance(sizes, list) and len(sizes) == 2:
                            self.splitter.setSizes(sizes)
                            return
            
            # 默认比例：文件表格占70%，提示词占30%
            self.splitter.setSizes([700, 300])
        except Exception as e:
            logger.debug(f"加载splitter状态失败: {e}")
            self.splitter.setSizes([700, 300])
    
    def _save_splitter_state(self, pos: int, index: int):
        """保存splitter状态"""
        try:
            import json
            import os
            
            config_path = os.path.expanduser("~/.doc_summarizer_config.json")
            
            # 读取现有配置
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
            else:
                config = {}
            
            # 更新splitter尺寸配置
            config["splitter_sizes"] = self.splitter.sizes()
            
            # 保存配置
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            logger.debug(f"保存splitter状态失败: {e}")
    
    def _update_progress(self, message: str, current: int, total: int):
        self.status_label.setText(message)
        if current >= 0 and total > 0:
            self.progress_bar.setValue(int((current / total) * 100))
    
    def _generate_from_cache(self, files):
        """从缓存生成输出文件，不执行新的处理流程"""
        from models import TaskResult
        
        self.status_label.setText("正在从缓存生成输出...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        # 过滤出已完成的文件
        completed_files = [f for f in files if f.status == FileStatus.COMPLETED]
        if not completed_files:
            QMessageBox.warning(self, "提示", "没有找到已处理完成的文件！")
            self.progress_bar.setVisible(False)
            return
        
        try:
            output_format = self.format_combo.currentData()
            save_individual = self.save_individual_check.isChecked()
            
            # 生成任务结果
            task_result = TaskResult(
                total_files=len(completed_files),
                success_count=len(completed_files),
                failed_count=0,
                skipped_count=0,
                total_tokens=sum(f.token_usage or 0 for f in completed_files),
                total_time=0,
                processed_files=completed_files,
                failed_files=[]
            )
            
            # 生成输出文件
            from output_generators import get_generator, get_file_extension
            
            output_dir = Path.home() / "Desktop"
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_name = f"文档汇总总结_{timestamp}{get_file_extension(output_format)}"
            output_path = output_dir / output_name
            
            generator = get_generator(output_format)
            generator.generate_document(completed_files, task_result, output_path)
            
            self.progress_bar.setValue(100)
            self.status_label.setText("✅ 从缓存生成完成！")
            
            # 显示成功消息
            msg = f"🎉 已从缓存生成 {len(completed_files)} 个文件的输出！\n\n"
            msg += f"输出文件: {output_path}\n"
            msg += f"使用Token: {task_result.total_tokens}"
            QMessageBox.information(self, "成功", msg)
            
            # 预览文件（仅HTML格式）
            if output_format == "html" and self.preview_check.isChecked():
                import webbrowser
                webbrowser.open(str(output_path))
                
        except Exception as e:
            logger.error(f"从缓存生成失败: {e}", exc_info=True)
            QMessageBox.error(self, "错误", f"从缓存生成失败: {str(e)}")
        finally:
            self.progress_bar.setVisible(False)

    def _processing_finished(self, result):
        self.is_processing = False
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.progress_bar.setVisible(False)
        self._refresh_table()

        logger.info("开始记录成本和历史记录...")
        
        # 记录成本和历史记录
        try:
            provider = self.config.get("api.provider", "silicon")
            model = self.config.get(f"api.{provider}.model", "")
            
            logger.info(f"  配置: provider={provider}, model={model}")
            
            # 初始化成本追踪和历史记录管理器
            from cost import CostTracker
            from db import HistoryManager, HistoryRecord
            cost_tracker = CostTracker()
            history_manager = HistoryManager()
            
            # 查看结果对象是否有processed_files
            has_processed_files = hasattr(result, 'processed_files')
            logger.info(f"  result.has_processed_files: {has_processed_files}")
            
            # 直接使用result.processed_files，因为它最准确
            records_added = 0
            cost_records_added = 0
            
            if has_processed_files:
                logger.info(f"  使用result.processed_files, 长度: {len(result.processed_files)}")
                
                for file_item in result.processed_files:
                    logger.info(f"  处理文件: {file_item.path.name}, 状态: {file_item.status}")
                    try:
                        # 首先更新self.files中的对应项
                        for i, orig_file in enumerate(self.files):
                            if orig_file.path == file_item.path:
                                self.files[i] = file_item
                                logger.info(f"    - 更新self.files[{i}]")
                                break
                        
                        # 记录成本和历史（使用枚举值比较，避免中英文错误）
                        if file_item.status in [FileStatus.COMPLETED, FileStatus.FAILED]:
                            logger.info(f"    - 符合记录条件")
                            
                            # 记录成本（仅成功的文件有token使用）
                            if file_item.token_usage and file_item.status == FileStatus.COMPLETED:
                                logger.info(f"    - 记录成本: {file_item.token_usage} tokens")
                                cost_tracker.record_usage(
                                    provider=provider,
                                    model=model,
                                    input_tokens=int(file_item.token_usage * 0.6),
                                    output_tokens=int(file_item.token_usage * 0.4)
                                )
                                cost_records_added += 1
                            
                            # 记录历史记录
                            start_time = file_item.start_time.isoformat() if file_item.start_time else None
                            end_time = file_item.end_time.isoformat() if file_item.end_time else None
                            
                            record = HistoryRecord(
                                file_path=str(file_item.path),
                                file_name=file_item.path.name,
                                file_type=file_item.file_type.value,
                                status=file_item.status.value,
                                summary=file_item.summary,
                                error_message=file_item.error_message,
                                token_usage=file_item.token_usage or 0,
                                model=model,
                                provider=provider,
                                start_time=start_time,
                                end_time=end_time,
                                custom_prompt=file_item.custom_prompt
                            )
                            history_manager.add_record(record)
                            records_added += 1
                            logger.info(f"    - 历史记录已添加: {file_item.path.name}")
                    except Exception as file_err:
                        logger.error(f"  处理文件 {file_item.path.name} 时出错: {file_err}", exc_info=True)
            else:
                logger.warning("  没有找到result.processed_files，无法记录")
            
            logger.info(f"记录完成: 历史记录 {records_added} 条, 成本记录 {cost_records_added} 条")
        
        except Exception as e:
            logger.error(f"记录成本和历史失败: {e}", exc_info=True)

        msg = f"处理完成！\n\n"
        msg += f"总文件数: {result.total_files}\n"
        msg += f"成功: {result.success_count}\n"
        msg += f"失败: {result.failed_count}\n"
        msg += f"跳过: {result.skipped_count}\n"
        msg += f"总Token数: {result.total_tokens}\n"
        msg += f"总耗时: {result.total_time:.2f}秒"
        
        summary_file_path = None
        if hasattr(result, 'summary_file_path') and result.summary_file_path:
            summary_file_path = result.summary_file_path
            msg += f"\n\n📄 汇总文件已生成:\n{summary_file_path}"

        QMessageBox.information(self, "完成", msg)
        
        # 如果是HTML格式且勾选了预览，自动打开
        if self.format_combo.currentData() == "html" and self.preview_check.isChecked() and summary_file_path:
            import webbrowser
            try:
                webbrowser.open(summary_file_path)
            except Exception as e:
                print(f"打开文件失败: {e}")

    def _processing_error(self, error_msg):
        QMessageBox.critical(self, "错误", error_msg)

    def _stop_processing(self):
        """停止处理"""
        if self.concurrent_processor:
            self.concurrent_processor.stop()
        self.status_label.setText("正在停止...")

    def _start_processing(self):
        if not self.files:
            QMessageBox.warning(self, "提示", "请先添加文件！")
            return

        provider = self.config.get("api.provider", "silicon")
        api_key = self.config.get_api_key(provider)
        
        if not api_key:
            QMessageBox.warning(self, "提示", "请先配置API Key！")
            self._show_settings()
            return

        selected_files = []
        for row in range(self.table.rowCount()):
            checkbox = self.table.cellWidget(row, 0)
            if checkbox and checkbox.isChecked():
                file_item = self.files[row]
                file_item.custom_prompt = self.prompt_edit.toPlainText()
                selected_files.append(file_item)

        if not selected_files:
            QMessageBox.warning(self, "提示", "请至少选择一个文件！")
            return
        
        # 检查是否有已处理过的文件
        processed_files = [f for f in selected_files if f.status == FileStatus.COMPLETED]
        if processed_files:
            # 显示重新处理确认对话框
            dialog = ReprocessConfirmDialog(len(processed_files), self)
            result = dialog.exec_()
            
            if result == QDialog.Rejected:
                # 用户点击取消
                return
            
            action = dialog.get_action()
            if action == ReprocessConfirmDialog.ACTION_USE_CACHE:
                # 使用缓存生成，不执行新的处理流程
                self._generate_from_cache(selected_files)
                return
            # ACTION_REPROCESS 则继续正常处理流程

        base_url = self.config.get(f"api.{provider}.base_url", "")
        model = self.config.get(f"api.{provider}.model", "")
        temperature = self.config.get(f"api.{provider}.temperature", 0.7)
        max_tokens = self.config.get(f"api.{provider}.max_tokens", 16000)
        timeout = self.config.get(f"api.{provider}.timeout", 60)
        max_retries = self.config.get(f"api.{provider}.max_retries", 2)

        llm_client = LLMClient(
            base_url=base_url,
            api_key=api_key,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
            max_retries=max_retries
        )

        self.is_processing = True
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        
        # 安全地断开之前的连接并连接新的处理函数
        try:
            self.stop_btn.clicked.disconnect()
        except:
            pass  # 如果没有连接，忽略错误
        self.stop_btn.clicked.connect(self._stop_processing)
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)

        signals = WorkerSignals()
        signals.progress.connect(self._update_progress)
        signals.finished.connect(self._processing_finished)
        signals.error.connect(self._processing_error)

        def run():
            try:
                save_individual = self.save_individual_check.isChecked()
                output_format = self.format_combo.currentData()
                
                # 获取并发设置
                max_workers = self.config.get("concurrency.max_workers", 4)
                qps_limit = self.config.get("concurrency.qps_limit", 2.0)
                
                # 创建并发处理器
                self.concurrent_processor = ConcurrentProcessor(
                    document_processor=self.processor,
                    config=self.config,
                    max_workers=max_workers,
                    qps_limit=qps_limit
                )
                
                # 使用并发处理器处理文件
                result = self.concurrent_processor.process_files(
                    selected_files,
                    llm_client,
                    progress_callback=signals.progress.emit,
                    save_individual_files=save_individual,
                    output_format=output_format
                )
                
                signals.finished.emit(result)
            except Exception as e:
                # 使用统一的错误处理框架
                user_message = get_user_friendly_message(e)
                logger.error(f"处理文件时发生错误: {type(e).__name__}: {str(e)}", exc_info=True)
                signals.error.emit(user_message)
            finally:
                self.concurrent_processor = None

        thread = Thread(target=run)
        thread.start()


# main() removed - workbench provides QApplication
