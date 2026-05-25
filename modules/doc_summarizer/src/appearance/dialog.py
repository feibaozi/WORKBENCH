
"""
Appearance Settings Dialog - 外观设置对话框
提供完整的外观设置界面
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QWidget, QListWidget,
    QListWidgetItem, QStackedWidget, QLabel, QPushButton,
    QButtonGroup, QRadioButton, QCheckBox, QSlider,
    QSpinBox, QComboBox, QGroupBox, QFormLayout,
    QDialogButtonBox, QFrame, QScrollArea, QGridLayout
)
from PyQt5.QtCore import Qt, pyqtSignal, QSize
from PyQt5.QtGui import QFont, QIcon

from .themes import ThemeManager, get_preset_themes
from .config import AppearanceConfig


class AppearanceSettingsDialog(QDialog):
    """外观设置主对话框"""
    
    # 信号
    theme_changed = pyqtSignal(str)
    settings_applied = pyqtSignal()
    
    def __init__(self, config=None, parent=None):
        super().__init__(parent)
        
        self.theme_manager = ThemeManager()
        self.config = config or AppearanceConfig()
        self.temp_config = AppearanceConfig()
        self.temp_config.__dict__.update(self.config.__dict__)
        
        self.setWindowTitle("⚙️ 外观设置")
        self.setMinimumSize(800, 600)
        self.resize(900, 650)
        
        self._init_ui()
        self._load_current_settings()
    
    def _init_ui(self):
        """初始化界面"""
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 左侧导航
        self.nav_list = QListWidget()
        self.nav_list.setFixedWidth(200)
        self._setup_navigation()
        self.nav_list.currentRowChanged.connect(self._switch_page)
        main_layout.addWidget(self.nav_list)
        
        # 右侧内容
        self.page_stack = QStackedWidget()
        
        # 页面1 - 主题设置
        self.theme_page = self._create_theme_page()
        self.page_stack.addWidget(self.theme_page)
        
        # 页面2 - 布局设置
        self.layout_page = self._create_layout_page()
        self.page_stack.addWidget(self.layout_page)
        
        # 页面3 - 字体设置
        self.font_page = self._create_font_page()
        self.page_stack.addWidget(self.font_page)
        
        # 页面4 - 效果设置
        self.effects_page = self._create_effects_page()
        self.page_stack.addWidget(self.effects_page)
        
        main_layout.addWidget(self.page_stack, stretch=1)
        
        # 底部按钮栏
        buttons_layout = QHBoxLayout()
        buttons_layout.setContentsMargins(15, 10, 15, 15)
        
        reset_btn = QPushButton("恢复默认")
        reset_btn.clicked.connect(self._reset_to_default)
        
        apply_btn = QPushButton("应用")
        apply_btn.clicked.connect(self._apply_settings)
        
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self._ok_clicked)
        
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        
        buttons_layout.addWidget(reset_btn)
        buttons_layout.addStretch()
        buttons_layout.addWidget(apply_btn)
        buttons_layout.addWidget(ok_btn)
        buttons_layout.addWidget(cancel_btn)
        
        total_layout = QVBoxLayout()
        total_layout.setContentsMargins(0, 0, 0, 0)
        total_layout.addLayout(main_layout, stretch=1)
        total_layout.addLayout(buttons_layout)
        
        self.setLayout(total_layout)
    
    def _setup_navigation(self):
        """设置导航项"""
        nav_items = [
            ("🎨", "主题设置"),
            ("📐", "布局设置"),
            ("📝", "字体设置"),
            ("✨", "效果设置"),
        ]
        
        for icon_text, name in nav_items:
            item = QListWidgetItem(f"{icon_text}  {name}")
            item.setSizeHint(QSize(180, 45))
            self.nav_list.addItem(item)
        
        self.nav_list.setCurrentRow(0)
    
    def _create_theme_page(self) -> QWidget:
        """创建主题设置页面"""
        page = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # 预设主题选择
        themes_group = QGroupBox("预设主题")
        themes_layout = QGridLayout()
        
        self.theme_buttons = QButtonGroup(self)
        themes = get_preset_themes()
        
        # 主题卡片
        row, col = 0, 0
        for theme_id, theme in themes.items():
            theme_card = self._create_theme_card(theme_id, theme)
            themes_layout.addWidget(theme_card, row, col)
            
            col += 1
            if col >= 3:
                col = 0
                row += 1
        
        themes_group.setLayout(themes_layout)
        layout.addWidget(themes_group)
        
        # 深色模式选项
        dark_group = QGroupBox("深色模式")
        dark_layout = QVBoxLayout()
        
        self.dark_mode_check = QCheckBox("启用深色模式")
        self.dark_mode_check.toggled.connect(self._on_dark_mode_toggled)
        dark_layout.addWidget(self.dark_mode_check)
        
        self.auto_switch_check = QCheckBox("自动切换（按时间）")
        self.auto_switch_check.setToolTip("在指定时间自动切换到深色主题")
        dark_layout.addWidget(self.auto_switch_check)
        
        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("切换时间:"))
        self.switch_time_combo = QComboBox()
        self.switch_time_combo.addItems([f"{h:02d}:00" for h in range(17, 24)])
        self.switch_time_combo.addItems([f"{h:02d}:00" for h in range(0, 7)])
        time_layout.addWidget(self.switch_time_combo)
        time_layout.addStretch()
        dark_layout.addLayout(time_layout)
        
        dark_group.setLayout(dark_layout)
        layout.addWidget(dark_group)
        
        layout.addStretch()
        page.setLayout(layout)
        return page
    
    def _create_theme_card(self, theme_id: str, theme):
        """创建主题卡片"""
        card = QFrame()
        card.setFrameShape(QFrame.Box)
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {theme.colors.background_secondary};
                border: 2px solid {theme.colors.border};
                border-radius: 8px;
                padding: 10px;
            }}
            QFrame:hover {{
                border-color: {theme.colors.primary};
            }}
        """)
        
        layout = QVBoxLayout()
        
        # 主题预览
        preview = QFrame()
        preview.setFixedHeight(60)
        preview.setStyleSheet(f"""
            QFrame {{
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {theme.colors.primary}, stop:1 {theme.colors.accent});
                border-radius: 4px;
            }}
        """)
        layout.addWidget(preview)
        
        # 主题名称
        name_label = QLabel(theme.name)
        name_label.setAlignment(Qt.AlignCenter)
        name_label.setFont(QFont("Arial", 12, QFont.Bold))
        layout.addWidget(name_label)
        
        # 描述
        desc_label = QLabel(theme.description)
        desc_label.setAlignment(Qt.AlignCenter)
        desc_label.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(desc_label)
        
        # 选择按钮
        select_btn = QRadioButton("选择")
        select_btn.setProperty("theme_id", theme_id)
        self.theme_buttons.addButton(select_btn)
        select_btn.toggled.connect(lambda checked, t=theme_id: self._on_theme_selected(t, checked))
        layout.addWidget(select_btn, 0, Qt.AlignCenter)
        
        card.setLayout(layout)
        card.setCursor(Qt.PointingHandCursor)
        return card
    
    def _create_layout_page(self) -> QWidget:
        """创建设置页面"""
        page = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # 布局选项
        layout_group = QGroupBox("布局设置")
        form_layout = QFormLayout()
        
        # 标签页位置
        self.tabs_position_combo = QComboBox()
        self.tabs_position_combo.addItem("顶部", "top")
        self.tabs_position_combo.addItem("左侧", "left")
        form_layout.addRow("标签页位置:", self.tabs_position_combo)
        
        # 列表密度
        self.density_combo = QComboBox()
        self.density_combo.addItem("紧凑", "compact")
        self.density_combo.addItem("标准", "standard")
        self.density_combo.addItem("舒适", "comfortable")
        form_layout.addRow("列表密度:", self.density_combo)
        
        # 侧边栏宽度
        self.sidebar_width_spin = QSpinBox()
        self.sidebar_width_spin.setRange(200, 400)
        self.sidebar_width_spin.setSuffix(" px")
        form_layout.addRow("侧边栏宽度:", self.sidebar_width_spin)
        
        # 工具栏图标大小
        self.icon_size_combo = QComboBox()
        self.icon_size_combo.addItem("小", "small")
        self.icon_size_combo.addItem("中", "medium")
        self.icon_size_combo.addItem("大", "large")
        form_layout.addRow("图标大小:", self.icon_size_combo)
        
        layout_group.setLayout(form_layout)
        layout.addWidget(layout_group)
        
        # 显示选项
        display_group = QGroupBox("显示选项")
        display_layout = QVBoxLayout()
        
        self.show_welcome_check = QCheckBox("显示欢迎区域")
        display_layout.addWidget(self.show_welcome_check)
        
        display_group.setLayout(display_layout)
        layout.addWidget(display_group)
        
        layout.addStretch()
        page.setLayout(layout)
        return page
    
    def _create_font_page(self) -> QWidget:
        """创建字体设置页面"""
        page = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # 字体设置
        font_group = QGroupBox("字体设置")
        form_layout = QFormLayout()
        
        # 字体
        self.font_combo = QComboBox()
        self.font_combo.addItems(["系统默认", "微软雅黑", "苹方", "Segoe UI", "Arial"])
        form_layout.addRow("字体:", self.font_combo)
        
        # 字号
        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(12, 18)
        self.font_size_spin.setSuffix(" px")
        form_layout.addRow("字号:", self.font_size_spin)
        
        # 行高
        self.line_height_spin = QSpinBox()
        self.line_height_spin.setRange(12, 20)
        self.line_height_spin.setSuffix(" (1.0-2.0)")
        form_layout.addRow("行高:", self.line_height_spin)
        
        font_group.setLayout(form_layout)
        layout.addWidget(font_group)
        
        # 预览区域
        preview_group = QGroupBox("字体预览")
        preview_layout = QVBoxLayout()
        
        preview_text = QLabel("这是一段预览文字，用于查看字体设置的效果。\nThe quick brown fox jumps over the lazy dog.")
        preview_text.setWordWrap(True)
        preview_text.setStyleSheet("padding: 15px; background-color: white; border-radius: 8px;")
        preview_layout.addWidget(preview_text)
        
        preview_group.setLayout(preview_layout)
        layout.addWidget(preview_group)
        
        layout.addStretch()
        page.setLayout(layout)
        return page
    
    def _create_effects_page(self) -> QWidget:
        """创建效果设置页面"""
        page = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # 视觉效果
        effects_group = QGroupBox("视觉效果")
        form_layout = QFormLayout()
        
        # 圆角
        self.radius_spin = QSpinBox()
        self.radius_spin.setRange(0, 16)
        self.radius_spin.setSuffix(" px")
        form_layout.addRow("圆角大小:", self.radius_spin)
        
        # 阴影
        self.shadow_combo = QComboBox()
        self.shadow_combo.addItems(["无", "轻", "标准", "重"])
        form_layout.addRow("阴影强度:", self.shadow_combo)
        
        effects_group.setLayout(form_layout)
        layout.addWidget(effects_group)
        
        # 动画选项
        anim_group = QGroupBox("动画设置")
        anim_layout = QVBoxLayout()
        
        self.enable_anim_check = QCheckBox("启用界面动画")
        anim_layout.addWidget(self.enable_anim_check)
        
        anim_group.setLayout(anim_layout)
        layout.addWidget(anim_group)
        
        layout.addStretch()
        page.setLayout(layout)
        return page
    
    def _load_current_settings(self):
        """加载当前设置"""
        # 主题
        theme_id = self.config.current_theme
        for btn in self.theme_buttons.buttons():
            if btn.property("theme_id") == theme_id:
                btn.setChecked(True)
                break
        
        self.dark_mode_check.setChecked(self.config.use_dark_mode)
        self.auto_switch_check.setChecked(self.config.auto_switch_theme)
        self.switch_time_combo.setCurrentText(self.config.switch_theme_time)
        
        # 布局
        tabs_pos_index = 0 if self.config.tabs_position == "top" else 1
        self.tabs_position_combo.setCurrentIndex(tabs_pos_index)
        
        density_map = {"compact": 0, "standard": 1, "comfortable": 2}
        self.density_combo.setCurrentIndex(density_map.get(self.config.list_density, 1))
        
        self.sidebar_width_spin.setValue(self.config.sidebar_width)
        
        icon_size_map = {"small": 0, "medium": 1, "large": 2}
        self.icon_size_combo.setCurrentIndex(icon_size_map.get(self.config.toolbar_icon_size, 1))
        
        self.show_welcome_check.setChecked(self.config.show_welcome)
        
        # 字体
        font_index = max(0, self.font_combo.findText(self.config.font_family))
        if font_index >= 0:
            self.font_combo.setCurrentIndex(font_index)
        
        self.font_size_spin.setValue(self.config.base_font_size)
        self.line_height_spin.setValue(int(self.config.line_height * 10))
        
        # 效果
        self.radius_spin.setValue(self.config.border_radius)
        
        shadow_map = {"none": 0, "light": 1, "standard": 2, "heavy": 3}
        self.shadow_combo.setCurrentIndex(shadow_map.get(self.config.shadow_level, 1))
        
        self.enable_anim_check.setChecked(self.config.enable_animations)
    
    def _collect_settings(self):
        """收集当前界面的设置"""
        # 主题
        theme_btn = self.theme_buttons.checkedButton()
        if theme_btn:
            self.temp_config.current_theme = theme_btn.property("theme_id")
        
        self.temp_config.use_dark_mode = self.dark_mode_check.isChecked()
        self.temp_config.auto_switch_theme = self.auto_switch_check.isChecked()
        self.temp_config.switch_theme_time = self.switch_time_combo.currentText()
        
        # 布局
        tabs_pos_text = self.tabs_position_combo.currentText()
        self.temp_config.tabs_position = "left" if "左侧" in tabs_pos_text else "top"
        
        density_text = self.density_combo.currentText()
        density_map = {"紧凑": "compact", "标准": "standard", "舒适": "comfortable"}
        self.temp_config.list_density = density_map.get(density_text, "standard")
        
        self.temp_config.sidebar_width = self.sidebar_width_spin.value()
        
        icon_size_text = self.icon_size_combo.currentText()
        icon_size_map = {"小": "small", "中": "medium", "大": "large"}
        self.temp_config.toolbar_icon_size = icon_size_map.get(icon_size_text, "medium")
        
        self.temp_config.show_welcome = self.show_welcome_check.isChecked()
        
        # 字体
        self.temp_config.font_family = self.font_combo.currentText()
        self.temp_config.base_font_size = self.font_size_spin.value()
        self.temp_config.line_height = self.line_height_spin.value() / 10.0
        
        # 效果
        self.temp_config.border_radius = self.radius_spin.value()
        
        shadow_text = self.shadow_combo.currentText()
        shadow_map = {"无": "none", "轻": "light", "标准": "standard", "重": "heavy"}
        self.temp_config.shadow_level = shadow_map.get(shadow_text, "light")
        
        self.temp_config.enable_animations = self.enable_anim_check.isChecked()
    
    def _apply_settings(self):
        """应用设置"""
        self._collect_settings()
        
        # 复制临时配置到实际配置
        self.config.__dict__.update(self.temp_config.__dict__)
        self.config.save()
        
        self.settings_applied.emit()
        
        # 发送主题变化信号
        self.theme_changed.emit(self.config.current_theme)
    
    def _ok_clicked(self):
        """确定按钮点击"""
        self._apply_settings()
        self.accept()
    
    def _reset_to_default(self):
        """恢复默认设置"""
        self.temp_config.reset()
        self._load_current_settings()
    
    def _switch_page(self, index):
        """切换页面"""
        self.page_stack.setCurrentIndex(index)
    
    def _on_theme_selected(self, theme_id: str, checked: bool):
        """主题选择事件"""
        if checked:
            theme = self.theme_manager.get_theme(theme_id)
            if theme:
                self.temp_config.use_dark_mode = theme.is_dark
                self.dark_mode_check.blockSignals(True)
                self.dark_mode_check.setChecked(theme.is_dark)
                self.dark_mode_check.blockSignals(False)
    
    def _on_dark_mode_toggled(self, checked: bool):
        """深色模式切换"""
        if checked:
            # 自动切换到深色主题
            for btn in self.theme_buttons.buttons():
                theme_id = btn.property("theme_id")
                if theme_id in ["dark", "night"]:
                    btn.setChecked(True)
                    break
        else:
            # 自动切换到浅色主题
            for btn in self.theme_buttons.buttons():
                theme_id = btn.property("theme_id")
                if theme_id in ["professional_blue", "natural_green", "elegant_purple", "warm_orange"]:
                    btn.setChecked(True)
                    break
