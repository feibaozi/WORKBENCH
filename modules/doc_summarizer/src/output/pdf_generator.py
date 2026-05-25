"""PDF格式输出生成器"""
from pathlib import Path
from datetime import datetime
from typing import List

from models import FileItem, TaskResult


class PDFGenerator:
    """PDF格式生成器"""
    
    def __init__(self):
        try:
            from reportlab.pdfgen import canvas
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, ListFlowable, ListItem
            from reportlab.lib.units import inch
            self.canvas = canvas
            self.A4 = A4
            self.colors = colors
            self.getSampleStyleSheet = getSampleStyleSheet
            self.Paragraph = Paragraph
            self.Spacer = Spacer
            self.Table = Table
            self.TableStyle = TableStyle
            self.ListFlowable = ListFlowable
            self.ListItem = ListItem
            self.inch = inch
            self.SimpleDocTemplate = SimpleDocTemplate
            self.available = True
        except ImportError:
            self.available = False
    
    def is_available(self) -> bool:
        """检查PDF生成是否可用"""
        return self.available
    
    def generate_document(self, processed_files: List[FileItem], task_result: TaskResult, output_path: Path, title: str = "文档汇总总结") -> Path:
        """生成PDF文档"""
        if not self.available:
            raise ImportError("需要安装 reportlab 库来生成PDF: pip install reportlab")
        
        doc = self.SimpleDocTemplate(
            str(output_path),
            pagesize=self.A4,
            leftMargin=72,
            rightMargin=72,
            topMargin=72,
            bottomMargin=72
        )
        
        styles = self._get_styles()
        story = []
        
        # 标题页
        story.append(self.Paragraph(title, styles['Title']))
        story.append(self.Spacer(1, 20))
        
        # 元数据
        metadata_text = (
            f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"总文件数: {task_result.total_files} | 成功: {task_result.success_count} | 失败: {task_result.failed_count}\n"
            f"Token消耗: {task_result.total_tokens} | 耗时: {task_result.total_time:.2f}秒"
        )
        story.append(self.Paragraph(metadata_text, styles['Metadata']))
        story.append(self.Spacer(1, 30))
        
        # 目录
        story.append(self.Paragraph("📋 目录", styles['Heading2']))
        story.append(self.Spacer(1, 10))
        
        toc_items = []
        for idx, file in enumerate(processed_files, 1):
            safe_name = self._safe_text(file.path.name)
            toc_items.append(f"{idx}. {safe_name}")
        
        toc_list = self.ListFlowable(
            [self.ListItem(self.Paragraph(item, styles['Normal'])) for item in toc_items],
            bulletType='bullet'
        )
        story.append(toc_list)
        story.append(self.Spacer(1, 30))
        
        # 文档内容
        for idx, file in enumerate(processed_files, 1):
            status_icon = "✅" if file.status.value == "已完成" else "❌" if file.status.value == "失败" else "⏭️"
            safe_name = self._safe_text(file.path.name)
            safe_filetype = self._safe_text(file.file_type.value.upper())
            safe_parent = self._safe_text(str(file.path.parent))
            
            # 文档标题
            story.append(self.Paragraph(f"{status_icon} {idx}. {safe_name}", styles['Heading2']))
            story.append(self.Spacer(1, 10))
            
            # 元信息表格
            meta_data = [
                ["类型", safe_filetype],
                ["路径", safe_parent],
                ["Token", str(file.token_usage or 0)]
            ]
            meta_table = self.Table(meta_data, colWidths=[1.5 * self.inch, 5 * self.inch])
            meta_table.setStyle(self.TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), self.colors.lightblue),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('FONTNAME', (0, 0), (-1, -1), 'SimHei'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
            ]))
            story.append(meta_table)
            story.append(self.Spacer(1, 15))
            
            # 总结内容
            if file.summary:
                formatted_summary = self._format_summary(file.summary)
                for part in formatted_summary:
                    if part['type'] == 'heading':
                        story.append(self.Paragraph(part['content'], styles['Heading3']))
                    elif part['type'] == 'paragraph':
                        story.append(self.Paragraph(part['content'], styles['Normal']))
                    elif part['type'] == 'list':
                        list_items = [self.ListItem(self.Paragraph(item, styles['Normal'])) for item in part['content']]
                        story.append(self.ListFlowable(list_items, bulletType='bullet'))
            elif file.error_message:
                error_text = f"❌ {self._safe_text(file.error_message)}"
                error_style = ParagraphStyle(
                    'Error',
                    parent=styles['Normal'],
                    textColor=self.colors.red
                )
                story.append(self.Paragraph(error_text, error_style))
            
            story.append(self.Spacer(1, 25))
        
        # 页脚
        footer_text = "由文档智能总结系统生成"
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontSize=10,
            textColor=self.colors.gray,
            alignment=1  # CENTER
        )
        story.append(self.Paragraph(footer_text, footer_style))
        
        doc.build(story)
        return output_path
    
    def _get_styles(self):
        """获取样式表"""
        styles = self.getSampleStyleSheet()
        
        # 标题样式
        styles.add(ParagraphStyle(
            'Title',
            fontSize=24,
            fontName='SimHei',
            alignment=1,  # CENTER
            spaceAfter=20,
            textColor=self.colors.darkblue
        ))
        
        # 元数据样式
        styles.add(ParagraphStyle(
            'Metadata',
            fontSize=11,
            fontName='SimHei',
            alignment=1,
            spaceAfter=10
        ))
        
        # 二级标题
        styles.add(ParagraphStyle(
            'Heading2',
            fontSize=14,
            fontName='SimHei',
            textColor=self.colors.darkblue,
            spaceBefore=15,
            spaceAfter=5,
            bold=True
        ))
        
        # 三级标题
        styles.add(ParagraphStyle(
            'Heading3',
            fontSize=12,
            fontName='SimHei',
            textColor=self.colors.darkgreen,
            spaceBefore=10,
            spaceAfter=5,
            bold=True
        ))
        
        # 正文样式
        styles.add(ParagraphStyle(
            'Normal',
            fontSize=11,
            fontName='SimHei',
            leading=18,
            spaceAfter=8
        ))
        
        return styles
    
    def _safe_text(self, text) -> str:
        """安全处理文本"""
        if not text:
            return ""
        try:
            if isinstance(text, bytes):
                text = text.decode('utf-8', errors='replace')
            elif not isinstance(text, str):
                text = str(text)
        except:
            text = str(text)
        # 替换特殊字符
        text = text.replace('\x00', '')
        return text
    
    def _format_summary(self, summary: str):
        """格式化总结内容"""
        lines = summary.split('\n')
        formatted = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if line.startswith('### '):
                formatted.append({'type': 'heading', 'content': line[4:]})
            elif line.startswith('## '):
                formatted.append({'type': 'heading', 'content': line[3:]})
            elif line.startswith('# '):
                formatted.append({'type': 'heading', 'content': line[2:]})
            elif line.startswith('- '):
                # 收集列表项
                list_items = []
                while line.startswith('- '):
                    content = line[2:].replace('**', '')
                    list_items.append(content)
                    lines = lines[1:] if len(lines) > 1 else []
                    line = lines[0].strip() if lines else ''
                if list_items:
                    formatted.append({'type': 'list', 'content': list_items})
                if line:
                    formatted.append({'type': 'paragraph', 'content': line.replace('**', '')})
            else:
                formatted.append({'type': 'paragraph', 'content': line.replace('**', '')})
        
        return formatted
