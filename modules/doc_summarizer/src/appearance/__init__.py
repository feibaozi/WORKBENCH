
"""
Appearance Module - 外观设置模块
提供主题、色彩、字体、布局等外观定制功能
"""

from .themes import ThemeManager, get_preset_themes
from .config import AppearanceConfig, AppearanceManager
from .styles import StyleGenerator
from .dialog import AppearanceSettingsDialog

__all__ = [
    "ThemeManager",
    "get_preset_themes",
    "AppearanceConfig",
    "AppearanceManager",
    "StyleGenerator",
    "AppearanceSettingsDialog"
]
