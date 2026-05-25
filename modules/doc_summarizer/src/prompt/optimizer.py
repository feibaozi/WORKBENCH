
from typing import Optional, List
from .templates import PromptTemplate
from .builder import PromptBuilder, SmartPromptBuilder, OutputStyle, OutputLength, LanguageStyle
from logger import get_logger

logger = get_logger(__name__)


class PromptOptimizer:
    """提示词优化器"""
    
    def __init__(self):
        self.builder = SmartPromptBuilder()
    
    def optimize(
        self,
        template: PromptTemplate,
        content: str,
        style: Optional[OutputStyle] = None,
        length: Optional[OutputLength] = None,
        language_style: Optional[LanguageStyle] = None
    ) -> str:
        """优化并构建最终的提示词"""
        if style:
            self.builder.set_style(style)
        if length:
            self.builder.set_length(length)
        if language_style:
            self.builder.set_language_style(language_style)
        
        logger.info(f"Optimizing prompt with template: {template.name}")
        return self.builder.build_smart(template.content, content)
    
    def quick_build(
        self,
        template: PromptTemplate,
        content: str
    ) -> str:
        """快速构建提示词（使用默认设置）"""
        return self.builder.build(template.content, content)
    
    def suggest_template(self, doc_type: str, purpose: Optional[str] = None) -> List[PromptTemplate]:
        """根据文档类型和用途推荐模板"""
        from .templates import TemplateManager
        manager = TemplateManager()
        
        suggestions = manager.list_templates(doc_type=doc_type)
        
        if purpose:
            # 根据目的进一步筛选
            purpose_keywords = {
                "study": ["course", "exam", "review"],
                "work": ["meeting", "document", "summary"],
                "review": ["knowledge", "card", "exam"]
            }
            keywords = purpose_keywords.get(purpose, [])
            if keywords:
                suggestions = [
                    t for t in suggestions 
                    if any(k in t.id.lower() or k in t.name.lower() for k in keywords)
                ]
        
        return suggestions[:5]  # 最多返回5个推荐
