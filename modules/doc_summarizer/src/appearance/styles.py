
"""
Appearance Styles - 样式表生成器
提供动态CSS样式生成功能
"""

from .themes import ThemeConfig
from .config import AppearanceConfig


class StyleGenerator:
    """样式表生成器"""
    
    def __init__(self, config: AppearanceConfig, theme: ThemeConfig):
        self.config = config
        self.theme = theme
        
    def generate_qss(self) -> str:
        """生成Qt样式表"""
        
        colors = self.theme.colors
        
        # 获取阴影样式
        shadow_style = self._get_shadow_style()
        
        # 获取圆角值
        radius = self.config.border_radius
        
        # 构建样式表
        qss = f"""
/* ========================================
   Document Summarizer - 自动生成样式表
   ======================================== */

/* 基础样式 */
QWidget {{
    font-family: {self._get_font_family()};
    font-size: {self.config.base_font_size}px;
    color: {colors.text_primary};
    background-color: {colors.background};
}}

/* 主窗口 */
QMainWindow {{
    background-color: {colors.background};
}}

/* 分组框 */
QGroupBox {{
    border: 1px solid {colors.border};
    border-radius: {radius}px;
    margin-top: 12px;
    padding-top: 18px;
    font-weight: 600;
    color: {colors.text_primary};
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    color: {colors.primary};
}}

/* 按钮样式 */
QPushButton {{
    background-color: {colors.primary};
    color: {colors.text_inverse};
    border: none;
    border-radius: {radius}px;
    padding: 8px 16px;
    font-weight: 600;
    {shadow_style}
}}

QPushButton:hover {{
    background-color: {colors.primary_hover};
}}

QPushButton:pressed {{
    background-color: {colors.primary_pressed};
}}

QPushButton:disabled {{
    background-color: {colors.border};
    color: {colors.text_disabled};
}}

/* 工具栏按钮特殊样式 */
QToolBar QPushButton {{
    padding: 6px 12px;
}}

/* 输入框 */
QLineEdit, QTextEdit, QPlainTextEdit {{
    background-color: {colors.background_secondary};
    border: 2px solid {colors.border};
    border-radius: {radius}px;
    padding: 8px;
    color: {colors.text_primary};
    selection-background-color: {colors.primary};
    selection-color: {colors.text_inverse};
}}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    border-color: {colors.primary};
}}

/* 下拉框 */
QComboBox {{
    background-color: {colors.background_secondary};
    border: 2px solid {colors.border};
    border-radius: {radius}px;
    padding: 6px 12px;
    min-height: 24px;
    color: {colors.text_primary};
}}

QComboBox:hover {{
    border-color: {colors.primary};
}}

QComboBox::drop-down {{
    border: none;
    width: 24px;
}}

QComboBox::down-arrow {{
    width: 16px;
    height: 16px;
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid {colors.primary};
}}

QComboBox QAbstractItemView {{
    background-color: {colors.background_secondary};
    border: 2px solid {colors.border};
    border-radius: {radius}px;
    padding: 4px;
    selection-background-color: {colors.primary};
    selection-color: {colors.text_inverse};
}}

/* 复选框 */
QCheckBox {{
    spacing: 6px;
    color: {colors.text_primary};
}}

QCheckBox::indicator {{
    width: 20px;
    height: 20px;
    border: 2px solid {colors.border};
    border-radius: 4px;
    background-color: {colors.background_secondary};
}}

QCheckBox::indicator:checked {{
    background-color: {colors.primary};
    border-color: {colors.primary};
    image: none;
}}

QCheckBox::indicator:checked::after {{
    content: '✓';
    color: {colors.text_inverse};
    font-size: 14px;
    font-weight: bold;
}}

/* 单选按钮 */
QRadioButton {{
    spacing: 6px;
    color: {colors.text_primary};
}}

QRadioButton::indicator {{
    width: 20px;
    height: 20px;
    border: 2px solid {colors.border};
    border-radius: 10px;
    background-color: {colors.background_secondary};
}}

QRadioButton::indicator:checked {{
    border-color: {colors.primary};
    background-color: {colors.primary};
}}

/* 进度条 */
QProgressBar {{
    border: 2px solid {colors.border};
    border-radius: {radius}px;
    text-align: center;
    background-color: {colors.background_secondary};
    height: 24px;
}}

QProgressBar::chunk {{
    background-color: {colors.primary};
    border-radius: {radius}px;
}}

/* 滑块 */
QSlider::groove:horizontal {{
    height: 8px;
    background: {colors.border};
    border-radius: 4px;
}}

QSlider::handle:horizontal {{
    width: 20px;
    height: 20px;
    margin: -6px 0;
    background: {colors.primary};
    border-radius: 10px;
}}

QSlider::add-page:horizontal {{
    background: {colors.border};
}}

QSlider::sub-page:horizontal {{
    background: {colors.primary};
}}

/* 滚动条 */
QScrollBar:vertical {{
    border: none;
    background: {colors.border};
    width: 10px;
    margin: 0;
    border-radius: 5px;
}}

QScrollBar::handle:vertical {{
    background: {colors.primary};
    min-height: 30px;
    border-radius: 5px;
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

QScrollBar:horizontal {{
    border: none;
    background: {colors.border};
    height: 10px;
    margin: 0;
    border-radius: 5px;
}}

QScrollBar::handle:horizontal {{
    background: {colors.primary};
    min-width: 30px;
    border-radius: 5px;
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}

/* 工具提示 */
QToolTip {{
    background-color: {colors.primary};
    color: {colors.text_inverse};
    border: 1px solid {colors.primary_hover};
    border-radius: {radius}px;
    padding: 6px 10px;
}}

/* 菜单 */
QMenu {{
    background-color: {colors.background_secondary};
    border: 1px solid {colors.border};
    border-radius: {radius}px;
    padding: 4px;
}}

QMenu::item {{
    padding: 6px 24px;
    border-radius: 4px;
}}

QMenu::item:selected {{
    background-color: {colors.primary};
    color: {colors.text_inverse};
}}

QMenu::separator {{
    height: 1px;
    background: {colors.border};
    margin: 4px 8px;
}}

/* 标签页 */
QTabWidget::pane {{
    border: 1px solid {colors.border};
    border-radius: {radius}px;
    background-color: {colors.background_secondary};
}}

QTabBar::tab {{
    background-color: {colors.border};
    color: {colors.text_secondary};
    padding: 8px 16px;
    margin-right: 2px;
    border-top-left-radius: {radius}px;
    border-top-right-radius: {radius}px;
}}

QTabBar::tab:selected {{
    background-color: {colors.primary};
    color: {colors.text_inverse};
}}

QTabBar::tab:hover:!selected {{
    background-color: {colors.primary_hover};
    color: {colors.text_inverse};
}}

/* 表格 */
QTableWidget {{
    background-color: {colors.background_secondary};
    border: 1px solid {colors.border};
    border-radius: {radius}px;
    gridline-color: {colors.border};
}}

QTableWidget::item {{
    padding: 4px;
}}

QTableWidget::item:selected {{
    background-color: {colors.primary};
    color: {colors.text_inverse};
}}

QTableWidget::item:hover {{
    background-color: {colors.primary}40;
}}

QHeaderView::section {{
    background-color: {colors.primary};
    color: {colors.text_inverse};
    padding: 6px;
    border: none;
    font-weight: 600;
}}

QTableWidget QTableCornerButton::section {{
    background-color: {colors.primary};
}}

/* 状态栏 */
QStatusBar {{
    background-color: {colors.background_secondary};
    border-top: 1px solid {colors.border};
}}

/* 消息框 */
QMessageBox {{
    background-color: {colors.background_secondary};
}}

QMessageBox QPushButton {{
    min-width: 80px;
}}

/* 微调框 */
QSpinBox, QDoubleSpinBox {{
    background-color: {colors.background_secondary};
    border: 2px solid {colors.border};
    border-radius: {radius}px;
    padding: 4px 8px;
    color: {colors.text_primary};
    min-height: 24px;
}}

QSpinBox:focus, QDoubleSpinBox:focus {{
    border-color: {colors.primary};
}}

QSpinBox::up-button, QDoubleSpinBox::up-button {{
    subcontrol-origin: border;
    subcontrol-position: right center;
    width: 20px;
    border-left: 1px solid {colors.border};
}}

QSpinBox::down-button, QDoubleSpinBox::down-button {{
    subcontrol-origin: border;
    subcontrol-position: right center;
    width: 20px;
    border-left: 1px solid {colors.border};
}}

/* 状态栏特殊样式 */
QStatusBar {{
    background-color: {colors.background_secondary};
}}
"""
        
        # 根据列表密度调整
        qss += self._get_density_style()
        
        return qss
    
    def _get_font_family(self) -> str:
        """获取字体家族字符串"""
        family_map = {
            "system-ui": "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
            "microsoft-yahei": "'Microsoft YaHei', '微软雅黑', sans-serif",
            "pingfang": "'PingFang SC', '苹方', sans-serif",
            "segoe-ui": "'Segoe UI', sans-serif"
        }
        return family_map.get(self.config.font_family, "system-ui, sans-serif")
    
    def _get_shadow_style(self) -> str:
        """获取阴影样式"""
        shadow_map = {
            "none": "",
            "light": "box-shadow: 0 2px 4px rgba(0,0,0,0.1);",
            "standard": "box-shadow: 0 4px 8px rgba(0,0,0,0.15);",
            "heavy": "box-shadow: 0 8px 16px rgba(0,0,0,0.2);"
        }
        return shadow_map.get(self.config.shadow_level, "")
    
    def _get_density_style(self) -> str:
        """根据列表密度调整样式"""
        if self.config.list_density == "compact":
            return """
QTableWidget::item {
    padding: 2px 4px;
}
QGroupBox {
    margin-top: 8px;
    padding-top: 14px;
}
"""
        elif self.config.list_density == "comfortable":
            return """
QTableWidget::item {
    padding: 8px 12px;
}
QGroupBox {
    margin-top: 16px;
    padding-top: 24px;
}
"""
        else:
            return ""
