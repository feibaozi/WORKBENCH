
from typing import Dict, Optional, Any
from datetime import datetime
from pathlib import Path
from enum import Enum


class PromptBuilder:
    """提示词构建器 - 支持变量替换和智能组合"""
    
    SUPPORTED_VARIABLES = {
        "filename": "文件名",
        "filetype": "文件类型",
        "pages": "页数",
        "keywords": "关键词",
        "now": "当前时间",
        "date": "当前日期",
        "content": "文档内容"
    }
    
    def __init__(self):
        self.variables: Dict[str, Any] = {}
        self._init_default_vars()
    
    def _init_default_vars(self):
        """初始化默认变量"""
        now = datetime.now()
        self.variables["now"] = now.strftime("%H:%M:%S")
        self.variables["date"] = now.strftime("%Y-%m-%d")
    
    def set_variable(self, name: str, value: Any):
        """设置变量"""
        self.variables[name] = value
    
    def set_file_info(self, file_path: Path, file_type: str, pages: Optional[int] = None):
        """设置文件相关信息"""
        self.variables["filename"] = file_path.name
        self.variables["filetype"] = file_type.upper()
        if pages:
            self.variables["pages"] = str(pages)
    
    def set_keywords(self, keywords: list):
        """设置关键词"""
        self.variables["keywords"] = ", ".join(keywords)
    
    def build(self, template: str, content: str) -> str:
        """构建最终的提示词"""
        # 更新时间变量
        now = datetime.now()
        self.variables["now"] = now.strftime("%H:%M:%S")
        self.variables["date"] = now.strftime("%Y-%m-%d")
        self.variables["content"] = content
        
        # 替换变量
        result = template
        for var_name, var_value in self.variables.items():
            placeholder = f"{{{var_name}}}"
            if placeholder in result:
                result = result.replace(placeholder, str(var_value))
        
        # 处理未替换的变量，给予默认值
        for var_name in self.SUPPORTED_VARIABLES:
            placeholder = f"{{{var_name}}}"
            if placeholder in result:
                if var_name == "content":
                    result = result.replace(placeholder, "")
                else:
                    result = result.replace(placeholder, f"[{var_name}]")
        
        return result
    
    def list_available_variables(self) -> Dict[str, str]:
        """列出可用的变量"""
        return self.SUPPORTED_VARIABLES.copy()
    
    def get_current_variables(self) -> Dict[str, Any]:
        """获取当前设置的变量"""
        return self.variables.copy()


class OutputStyle(Enum):
    CONCISE = "concise"
    STANDARD = "standard"
    DETAILED = "detailed"


class OutputLength(Enum):
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"
    CUSTOM = "custom"


class LanguageStyle(Enum):
    FORMAL = "formal"
    CASUAL = "casual"
    ACADEMIC = "academic"


class SmartPromptBuilder(PromptBuilder):
    """智能提示词构建器 - 支持风格和长度定制"""
    
    def __init__(self):
        super().__init__()
        self.style = OutputStyle.STANDARD
        self.length = OutputLength.MEDIUM
        self.language_style = LanguageStyle.CASUAL
    
    def set_style(self, style: OutputStyle):
        """设置输出风格"""
        self.style = style
    
    def set_length(self, length: OutputLength):
        """设置输出长度"""
        self.length = length
    
    def set_language_style(self, style: LanguageStyle):
        """设置语言风格"""
        self.language_style = style
    
    def build_smart(self, base_template: str, content: str) -> str:
        """智能构建提示词，加入风格和长度要求"""
        style_instructions = self._get_style_instructions()
        length_instructions = self._get_length_instructions()
        
        # 找到【输出格式】或【输出】部分，在后面插入要求
        if "【输出格式】" in base_template:
            parts = base_template.split("【输出格式】", 1)
            enhanced_template = (
                parts[0] 
                + "【输出格式】\n" 
                + style_instructions + "\n" 
                + length_instructions + "\n" 
                + parts[1]
            )
        elif "【输出】" in base_template:
            parts = base_template.split("【输出】", 1)
            enhanced_template = (
                parts[0] 
                + "【输出】\n" 
                + style_instructions + "\n" 
                + length_instructions + "\n" 
                + parts[1]
            )
        else:
            # 如果没有输出部分，在末尾添加
            enhanced_template = base_template + "\n\n【附加要求】\n" + style_instructions + "\n" + length_instructions
        
        return self.build(enhanced_template, content)
    
    def _get_style_instructions(self) -> str:
        """获取风格指令"""
        styles = {
            OutputStyle.CONCISE: "• 简洁风格：避免冗余，直击要点，多用短句",
            OutputStyle.STANDARD: "• 标准风格：平衡详略，表达清晰，段落分明",
            OutputStyle.DETAILED: "• 详细风格：充分展开，提供丰富细节和解释"
        }
        return styles.get(self.style, styles[OutputStyle.STANDARD])
    
    def _get_length_instructions(self) -> str:
        """获取长度指令"""
        lengths = {
            OutputLength.SHORT: "• 篇幅控制：简洁精要，总字数300-500字",
            OutputLength.MEDIUM: "• 篇幅控制：中等篇幅，总字数800-1500字",
            OutputLength.LONG: "• 篇幅控制：详细展开，总字数2000字以上"
        }
        return lengths.get(self.length, lengths[OutputLength.MEDIUM])
