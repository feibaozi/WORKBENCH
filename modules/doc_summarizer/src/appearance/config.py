
"""
Appearance Config - 外观配置管理
提供配置加载、保存和管理功能
"""

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, Any
from PyQt5.QtWidgets import QWidget
import json


@dataclass
class AppearanceConfig:
    """外观设置完整配置"""
    # 主题设置
    current_theme: str = "professional_blue"
    use_dark_mode: bool = False
    auto_switch_theme: bool = False
    switch_theme_time: str = "18:00"
    
    # 布局设置
    tabs_position: str = "top"  # top / left
    list_density: str = "standard"  # compact / standard / comfortable
    sidebar_width: int = 280
    toolbar_icon_size: str = "medium"  # small / medium / large
    show_welcome: bool = True
    
    # 字体设置
    font_family: str = "system-ui"
    base_font_size: int = 14
    line_height: float = 1.6
    
    # 效果设置
    border_radius: int = 8
    shadow_level: str = "light"  # none / light / standard / heavy
    enable_animations: bool = True
    
    @classmethod
    def load(cls, config_dir: Optional[Path] = None) -> 'AppearanceConfig':
        """从文件加载配置"""
        if config_dir is None:
            config_dir = Path.home() / ".doc_summarizer"
        
        config_file = config_dir / "appearance.json"
        
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return cls(**data)
            except Exception:
                pass
        
        return cls()
    
    def save(self, config_dir: Optional[Path] = None):
        """保存配置到文件"""
        if config_dir is None:
            config_dir = Path.home() / ".doc_summarizer"
        
        config_dir.mkdir(parents=True, exist_ok=True)
        config_file = config_dir / "appearance.json"
        
        try:
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(asdict(self), f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存外观配置失败: {e}")
    
    def reset(self):
        """重置为默认设置"""
        self.__init__()


class AppearanceManager:
    """外观管理器 - 协调主题和配置"""
    
    def __init__(self, config_dir: Optional[Path] = None):
        from .themes import ThemeManager
        from .styles import StyleGenerator
        
        self.config_dir = config_dir
        self.config = AppearanceConfig.load(config_dir)
        self.theme_manager = ThemeManager(config_dir)
        self.style_generator = None
        
        # 确保当前主题正确
        self.theme_manager.set_current_theme(self.config.current_theme)
        self._init_style_generator()
    
    def _init_style_generator(self):
        """初始化样式生成器"""
        from .styles import StyleGenerator
        self.style_generator = StyleGenerator(self.config, self.theme_manager.current_theme)
    
    def apply_config(self, widget: Optional[QWidget] = None):
        """应用当前配置到指定widget"""
        if not self.style_generator:
            self._init_style_generator()
        
        # 生成样式表
        qss = self.style_generator.generate_qss()
        
        if widget:
            widget.setStyleSheet(qss)
        
        return qss
    
    def apply_to_widget(self, widget: QWidget):
        """应用配置到特定widget"""
        return self.apply_config(widget)
    
    def get_style_sheet(self) -> str:
        """获取当前样式表"""
        if not self.style_generator:
            self._init_style_generator()
        return self.style_generator.generate_qss()
    
    def set_theme(self, theme_id: str) -> bool:
        """设置主题"""
        if self.theme_manager.set_current_theme(theme_id):
            self.config.current_theme = theme_id
            theme = self.theme_manager.current_theme
            if theme:
                self.config.use_dark_mode = theme.is_dark
            self.config.save(self.config_dir)
            self._init_style_generator()
            return True
        return False
    
    def update_config(self, **kwargs):
        """更新配置项"""
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
        
        self.config.save(self.config_dir)
        self._init_style_generator()
    
    def save_config(self):
        """保存当前配置"""
        self.config.save(self.config_dir)
    
    def reset_to_default(self):
        """重置为默认设置"""
        self.config.reset()
        self.config.save(self.config_dir)
        self.theme_manager.set_current_theme("professional_blue")
        self._init_style_generator()
