
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from enum import Enum
from pathlib import Path
import json


class Language(Enum):
    ZH = "zh"
    EN = "en"


@dataclass
class PromptTemplate:
    id: str
    name: str
    description: str
    content: str
    doc_types: List[str] = field(default_factory=list)
    rating: int = 3  # 1-5 stars
    language: Language = Language.ZH
    is_custom: bool = False
    variables: List[str] = field(default_factory=list)


class TemplateManager:
    """提示词模板管理器"""
    
    def __init__(self, config_dir: Optional[Path] = None):
        if config_dir is None:
            config_dir = Path.home() / ".doc_summarizer"
        self.config_dir = config_dir
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.templates: Dict[str, PromptTemplate] = {}
        self._init_builtin_templates()
        self._load_custom_templates()
    
    def _init_builtin_templates(self):
        """初始化内置模板库"""
        
        # 1. 课程总结模板
        self.templates["course_summary"] = PromptTemplate(
            id="course_summary",
            name="📚 课程总结",
            description="专为课程PPT设计的总结模板，提炼核心知识点",
            doc_types=["pptx", "ppt", "pdf"],
            rating=5,
            language=Language.ZH,
            is_custom=False,
            variables=["filename", "filetype", "keywords"],
            content="""你是一位专业的课程助教。请对以下课程内容进行深度总结，要求：

【文件信息】
文件名：{filename}
类型：{filetype}

【总结要求】
1. 课程概述（100字内）
2. 核心知识点（5-8个，每个10-30字）
3. 重点概念（3-5个，每个详细解释）
4. 学习建议（可选）

【输出格式】
# {filename} 课程总结

## 📋 课程概述
[此处填写]

## 🎯 核心知识点
- [知识点1]
- [知识点2]
...

## 💡 重点概念
### [概念1]
[详细解释]

### [概念2]
[详细解释]

## 📝 学习建议
[可选]

【内容】
{content}"""
        )
        
        # 2. 会议纪要模板
        self.templates["meeting_minutes"] = PromptTemplate(
            id="meeting_minutes",
            name="📋 会议纪要",
            description="提取会议要点、决议和待办事项",
            doc_types=["docx", "doc", "pdf", "txt"],
            rating=4,
            language=Language.ZH,
            is_custom=False,
            variables=["filename", "date", "now"],
            content="""你是一位专业的会议记录员。请将以下内容整理为结构化的会议纪要：

【会议信息】
文件：{filename}
生成时间：{now}

【纪要要求】
1. 会议主题和参与人员
2. 讨论要点
3. 形成的决议
4. 待办事项列表（包含负责人和截止日期）
5. 下次会议安排（如有）

【输出格式】
# 会议纪要

## 🎯 会议主题
[主题]

## 👥 参与人员
[人员]

## 💬 讨论要点
- [要点1]
- [要点2]
...

## ✅ 决议事项
- [决议1]
- [决议2]
...

## 📋 待办事项
| 任务 | 负责人 | 截止日期 | 状态 |
|------|--------|----------|------|
| [任务1] | [负责人] | [日期] | [状态] |
...

## 📅 下次会议
[安排]

【内容】
{content}"""
        )
        
        # 3. 文档摘要模板
        self.templates["document_summary"] = PromptTemplate(
            id="document_summary",
            name="📄 文档摘要",
            description="通用文档摘要，适用于各类技术文档和报告",
            doc_types=["docx", "doc", "pdf", "txt", "md"],
            rating=4,
            language=Language.ZH,
            is_custom=False,
            variables=["filename", "filetype"],
            content="""你是一位专业的文档编辑。请为以下文档生成清晰的摘要：

【文档信息】
文件名：{filename}
类型：{filetype}

【摘要要求】
1. 一句话总结全文
2. 主要内容概要（300字内）
3. 关键信息提取
4. 核心观点或结论

【输出格式】
# {filename} 文档摘要

## 📌 一句话总结
[一句话总结]

## 📝 内容概要
[300字内概要]

## 🔑 关键信息
- [信息1]
- [信息2]
...

## 💡 核心观点
[观点或结论]

【内容】
{content}"""
        )
        
        # 4. 知识卡片模板
        self.templates["knowledge_card"] = PromptTemplate(
            id="knowledge_card",
            name="🃏 知识卡片",
            description="生成适合快速复习的知识卡片格式",
            doc_types=["pptx", "ppt", "pdf", "docx"],
            rating=5,
            language=Language.ZH,
            is_custom=False,
            variables=["filename", "keywords"],
            content="""你是一位专业的知识整理师。请将以下内容整理为便于复习的知识卡片：

【文件】{filename}

【要求】
1. 为每个核心概念创建知识卡片
2. 包含定义、要点、示例（如有）
3. 简洁明了，便于记忆

【输出格式】
# 知识卡片集

---

## 🎴 卡片1：[主题]
### 定义
[定义]

### 要点
- [要点1]
- [要点2]

### 示例（可选）
[示例]

---

## 🎴 卡片2：[主题]
...

【内容】
{content}"""
        )
        
        # 5. 考试复习模板
        self.templates["exam_review"] = PromptTemplate(
            id="exam_review",
            name="📖 考试复习",
            description="针对考试复习的整理，包含考点和常见问题",
            doc_types=["pptx", "ppt", "pdf", "docx"],
            rating=5,
            language=Language.ZH,
            is_custom=False,
            variables=["filename"],
            content="""你是一位经验丰富的教师。请将以下内容整理为考试复习资料：

【课程】{filename}

【复习资料要求】
1. 考试重点章节
2. 核心考点清单
3. 常见考题类型
4. 答题技巧提示

【输出格式】
# 📖 考试复习指南

## 📚 重点章节
1. [章节1] - [重要性]
2. [章节2] - [重要性]
...

## 🎯 核心考点
### 考点1：[考点]
- 考察点：[内容]
- 常见题型：[题型]
- 复习建议：[建议]

### 考点2：[考点]
...

## 📝 常见考题
[列出常见题目类型]

## 💡 答题技巧
[技巧提示]

【内容】
{content}"""
        )
        
        # 6. English通用摘要模板
        self.templates["english_summary"] = PromptTemplate(
            id="english_summary",
            name="🌐 English Summary",
            description="英文文档摘要模板",
            doc_types=["pdf", "docx", "doc", "txt"],
            rating=3,
            language=Language.EN,
            is_custom=False,
            variables=["filename"],
            content="""You are a professional content summarizer. Please summarize the following document:

【Document】{filename}

【Requirements】
1. Executive summary (100 words max)
2. Key points
3. Main conclusions
4. Actionable insights (if any)

【Output】
# {filename} Summary

## 📋 Executive Summary
[100 words max]

## 🔑 Key Points
- [Point 1]
- [Point 2]
...

## 💡 Main Conclusions
[Conclusions]

## 🚀 Actionable Insights
[Insights]

【Content】
{content}"""
        )
    
    def _load_custom_templates(self):
        """加载自定义模板"""
        custom_file = self.config_dir / "custom_templates.json"
        if custom_file.exists():
            try:
                with open(custom_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for item in data:
                        template = PromptTemplate(
                            id=item["id"],
                            name=item["name"],
                            description=item["description"],
                            content=item["content"],
                            doc_types=item.get("doc_types", []),
                            rating=item.get("rating", 3),
                            language=Language(item.get("language", "zh")),
                            is_custom=True,
                            variables=item.get("variables", [])
                        )
                        self.templates[template.id] = template
            except Exception as e:
                print(f"Failed to load custom templates: {e}")
    
    def save_custom_templates(self):
        """保存自定义模板"""
        custom_file = self.config_dir / "custom_templates.json"
        custom_templates = [
            {
                "id": t.id,
                "name": t.name,
                "description": t.description,
                "content": t.content,
                "doc_types": t.doc_types,
                "rating": t.rating,
                "language": t.language.value,
                "variables": t.variables
            }
            for t in self.templates.values() if t.is_custom
        ]
        with open(custom_file, "w", encoding="utf-8") as f:
            json.dump(custom_templates, f, ensure_ascii=False, indent=2)
    
    def get_template(self, template_id: str) -> Optional[PromptTemplate]:
        """获取模板"""
        return self.templates.get(template_id)
    
    def list_templates(self, language: Optional[Language] = None, doc_type: Optional[str] = None) -> List[PromptTemplate]:
        """列出模板，可筛选"""
        templates = list(self.templates.values())
        if language:
            templates = [t for t in templates if t.language == language]
        if doc_type:
            templates = [t for t in templates if doc_type in t.doc_types or not t.doc_types]
        return sorted(templates, key=lambda x: -x.rating)
    
    def add_custom_template(self, template: PromptTemplate) -> bool:
        """添加自定义模板"""
        if template.id in self.templates:
            return False
        template.is_custom = True
        self.templates[template.id] = template
        self.save_custom_templates()
        return True
    
    def delete_custom_template(self, template_id: str) -> bool:
        """删除自定义模板"""
        if template_id in self.templates and self.templates[template_id].is_custom:
            del self.templates[template_id]
            self.save_custom_templates()
            return True
        return False
