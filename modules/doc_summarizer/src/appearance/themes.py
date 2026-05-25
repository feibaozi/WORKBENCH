
"""
Themes Module - 主题系统
提供预设主题、主题管理和样式应用功能
"""

from dataclasses import dataclass
from typing import Dict, List, Optional
from pathlib import Path
import json


@dataclass
class ThemeColors:
    """主题颜色配置"""
    # 主色调
    primary: str = "#2196F3"
    primary_hover: str = "#1976D2"
    primary_pressed: str = "#0D47A1"
    
    # 强调色
    accent: str = "#00BCD4"
    accent_hover: str = "#0097A7"
    
    # 状态色
    success: str = "#4CAF50"
    warning: str = "#FF9800"
    error: str = "#F44336"
    info: str = "#2196F3"
    
    # 背景色
    background: str = "#F5F7FA"
    background_secondary: str = "#FFFFFF"
    background_sidebar: str = "#F5F7FA"
    
    # 文字色
    text_primary: str = "#2C3E50"
    text_secondary: str = "#34495E"
    text_disabled: str = "#7F8C8D"
    text_inverse: str = "#FFFFFF"
    
    # 边框/分割线
    border: str = "#E0E0E0"
    divider: str = "#EEEEEE"
    
    # 阴影
    shadow: str = "rgba(0,0,0,0.1)"


@dataclass
class ThemeConfig:
    """完整主题配置"""
    name: str
    description: str
    is_dark: bool
    colors: ThemeColors
    font_family: str = "system-ui"
    font_size_base: int = 14
    border_radius: int = 8


# 预设主题定义
def get_preset_themes() -> Dict[str, ThemeConfig]:
    """获取所有预设主题"""
    themes = {}
    
    # 专业蓝主题（默认）
    themes["professional_blue"] = ThemeConfig(
        name="专业蓝",
        description="专业、现代的蓝色主题",
        is_dark=False,
        colors=ThemeColors(
            primary="#2196F3",
            primary_hover="#1976D2",
            accent="#00BCD4",
            success="#4CAF50",
            warning="#FF9800",
            error="#F44336",
            background="#F5F7FA",
            background_secondary="#FFFFFF",
            background_sidebar="#F5F7FA",
            text_primary="#2C3E50",
            text_secondary="#34495E",
            text_disabled="#7F8C8D",
            text_inverse="#FFFFFF",
            border="#E0E0E0",
            divider="#EEEEEE"
        )
    )
    
    # 自然绿主题
    themes["natural_green"] = ThemeConfig(
        name="自然绿",
        description="清新、环保的绿色主题",
        is_dark=False,
        colors=ThemeColors(
            primary="#4CAF50",
            primary_hover="#388E3C",
            accent="#00BCD4",
            success="#4CAF50",
            warning="#FF9800",
            error="#F44336",
            background="#F1F8F4",
            background_secondary="#FFFFFF",
            background_sidebar="#F1F8F4",
            text_primary="#2C3E50",
            text_secondary="#34495E",
            text_disabled="#7F8C8D",
            text_inverse="#FFFFFF",
            border="#D0E7D2",
            divider="#E8F5E9"
        )
    )
    
    # 优雅紫主题
    themes["elegant_purple"] = ThemeConfig(
        name="优雅紫",
        description="优雅、创意的紫色主题",
        is_dark=False,
        colors=ThemeColors(
            primary="#9C27B0",
            primary_hover="#7B1FA2",
            accent="#03A9F4",
            success="#4CAF50",
            warning="#FF9800",
            error="#F44336",
            background="#F3E5F5",
            background_secondary="#FFFFFF",
            background_sidebar="#F3E5F5",
            text_primary="#2C3E50",
            text_secondary="#34495E",
            text_disabled="#7F8C8D",
            text_inverse="#FFFFFF",
            border="#E1BEE7",
            divider="#F3E5F5"
        )
    )
    
    # 暖橙主题
    themes["warm_orange"] = ThemeConfig(
        name="暖橙",
        description="温暖、活力的橙色主题",
        is_dark=False,
        colors=ThemeColors(
            primary="#FF9800",
            primary_hover="#F57C00",
            accent="#FF5722",
            success="#4CAF50",
            warning="#FF9800",
            error="#F44336",
            background="#FFF8E1",
            background_secondary="#FFFFFF",
            background_sidebar="#FFF8E1",
            text_primary="#2C3E50",
            text_secondary="#34495E",
            text_disabled="#7F8C8D",
            text_inverse="#FFFFFF",
            border="#FFE0B2",
            divider="#FFF3E0"
        )
    )
    
    # 深色主题
    themes["dark"] = ThemeConfig(
        name="深色",
        description="护眼、专注的深色主题",
        is_dark=True,
        colors=ThemeColors(
            primary="#64B5F6",
            primary_hover="#42A5F5",
            accent="#4DD0E1",
            success="#81C784",
            warning="#FFB74D",
            error="#E57373",
            background="#121212",
            background_secondary="#1E1E1E",
            background_sidebar="#1E1E1E",
            text_primary="#E0E0E0",
            text_secondary="#B0B0B0",
            text_disabled="#757575",
            text_inverse="#212121",
            border="#424242",
            divider="#333333"
        )
    )
    
    # 暗夜主题
    themes["night"] = ThemeConfig(
        name="暗夜",
        description="极致低光的纯黑主题",
        is_dark=True,
        colors=ThemeColors(
            primary="#BB86FC",
            primary_hover="#9966CC",
            accent="#03DAC6",
            success="#4CAF50",
            warning="#FF9800",
            error="#CF6679",
            background="#000000",
            background_secondary="#0A0A0A",
            background_sidebar="#0A0A0A",
            text_primary="#E0E0E0",
            text_secondary="#BDBDBD",
            text_disabled="#616161",
            text_inverse="#000000",
            border="#242424",
            divider="#181818"
        )
    )
    
    return themes


class ThemeManager:
    """主题管理器"""
    
    def __init__(self, config_dir: Optional[Path] = None):
        if config_dir is None:
            config_dir = Path.home() / ".doc_summarizer"
        
        self.config_dir = config_dir
        self.config_dir.mkdir(parents=True, exist_ok=True)
        
        self.preset_themes = get_preset_themes()
        self.current_theme: ThemeConfig = self.preset_themes["professional_blue"]
        self.custom_themes: Dict[str, ThemeConfig] = {}
        
        self._load_custom_themes()
    
    def get_theme(self, theme_id: str) -> Optional[ThemeConfig]:
        """获取主题"""
        if theme_id in self.preset_themes:
            return self.preset_themes[theme_id]
        if theme_id in self.custom_themes:
            return self.custom_themes[theme_id]
        return None
    
    def set_current_theme(self, theme_id: str) -> bool:
        """设置当前主题"""
        theme = self.get_theme(theme_id)
        if theme:
            self.current_theme = theme
            return True
        return False
    
    def get_all_themes(self) -> Dict[str, ThemeConfig]:
        """获取所有主题（预设 + 自定义）"""
        all_themes = {}
        all_themes.update(self.preset_themes)
        all_themes.update(self.custom_themes)
        return all_themes
    
    def apply_theme_to_widget(self, widget):
        """将主题应用到Qt widget（基础实现）"""
        # 后续扩展，暂时使用基础样式
        pass
    
    def _load_custom_themes(self):
        """加载自定义主题"""
        custom_file = self.config_dir / "custom_themes.json"
        if custom_file.exists():
            try:
                with open(custom_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                # 简单实现，暂不完整支持
                pass
            except Exception:
                pass
