"""DOCX格式输出生成器"""
from pathlib import Path
from datetime import datetime
from typing import List

from models import FileItem, TaskResult


class DOCXGenerator:
    """DOCX格式生成器"""
    
    def __init__(self):
        try:
            from docx import Document
            from docx.shared import Pt, Cm
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            from docx.enum.section import WD_SECTION
            from docx.shared import RGBColor
            self.Document = Document
            self.Pt = Pt
            self.Cm = Cm
            self.WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH
            self.WD_SECTION = WD_SECTION
            self.RGBColor = RGBColor
            self.available = True
        except ImportError:
            self.available = False
    
    def is_available(self) -> bool:
        """检查DOCX生成是否可用"""
        return self.available
    
    def generate_document(self, processed_files: List[FileItem], task_result: TaskResult, output_path: Path, title: str = "文档汇总总结") -> Path:
        """生成DOCX文档"""
        if not self.available:
            raise ImportError("需要安装 python-docx 库来生成DOCX: pip install python-docx")
        
        doc = self.Document()
        
        # 设置页面
        section = doc.sections[0]
        section.top_margin = self.Cm(2.54)
        section.bottom_margin = self.Cm(2.54)
        section.left_margin = self.Cm(2.54)
        section.right_margin = self.Cm(2.54)
        
        # 添加标题
        title_para = doc.add_paragraph()
        title_para.alignment = self.WD_ALIGN_PARAGRAPH.CENTER
        title_run = title_para.add_run(f"📚 {title}")
        title_run.font.size = self.Pt(20)
        title_run.font.bold = True
        title_run.font.color.rgb = self.RGBColor(0, 51, 102)
        
        # 添加元数据
        doc.add_paragraph()
        meta_para = doc.add_paragraph()
        meta_para.alignment = self.WD_ALIGN_PARAGRAPH.CENTER
        meta_text = (
            f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | "
            f"总文件数: {task_result.total_files} | 成功: {task_result.success_count} | "
            f"Token消耗: {task_result.total_tokens} | 耗时: {task_result.total_time:.2f}秒"
        )
        meta_run = meta_para.add_run(meta_text)
        meta_run.font.size = self.Pt(10)
        meta_run.font.color.rgb = self.RGBColor(102, 102, 102)
        
        # 添加目录
        doc.add_paragraph()
        toc_heading = doc.add_heading("📋 目录", level=2)
        toc_heading.alignment = self.WD_ALIGN_PARAGRAPH.LEFT
        
        toc_list = doc.add_paragraph()
        for idx, file in enumerate(processed_files, 1):
            safe_name = self._safe_text(file.path.name)
            toc_list.add_run(f"\n{idx}. {safe_name}")
        
        # 添加分隔线
        doc.add_paragraph()
        doc.add_paragraph("---")
        doc.add_paragraph()
        
        # 添加文档内容
        for idx, file in enumerate(processed_files, 1):
            status_icon = "✅" if file.status.value == "已完成" else "❌" if file.status.value == "失败" else "⏭️"
            safe_name = self._safe_text(file.path.name)
            safe_filetype = self._safe_text(file.file_type.value.upper())
            safe_parent = self._safe_text(str(file.path.parent))
            
            # 文档标题
            heading = doc.add_heading(f"{status_icon} {idx}. {safe_name}", level=2)
            
            # 元信息
            meta_table = doc.add_table(rows=3, cols=2)
            meta_table.style = 'Table Grid'
            
            # 设置表格宽度
            table_width = section.page_width - section.left_margin - section.right_margin
            meta_table.autofit = False
            
            hdr_cells = meta_table.rows[0].cells
            hdr_cells[0].text = "类型"
            hdr_cells[1].text = safe_filetype
            
            hdr_cells = meta_table.rows[1].cells
            hdr_cells[0].text = "路径"
            hdr_cells[1].text = safe_parent
            
            hdr_cells = meta_table.rows[2].cells
            hdr_cells[0].text = "Token"
            hdr_cells[1].text = str(file.token_usage or 0)
            
            # 设置表格样式
            for row in meta_table.rows:
                for cell in row.cells:
                    paragraphs = cell.paragraphs
                    for paragraph in paragraphs:
                        paragraph.font.size = self.Pt(10)
                        if cell == row.cells[0]:
                            paragraph.font.bold = True
            
            doc.add_paragraph()
            
            # 总结内容
            if file.summary:
                self._add_formatted_summary(doc, file.summary)
            elif file.error_message:
                error_para = doc.add_paragraph()
                error_run = error_para.add_run(f"❌ {self._safe_text(file.error_message)}")
                error_run.font.color.rgb = self.RGBColor(255, 0, 0)
            
            doc.add_paragraph()
            back_to_toc = doc.add_paragraph()
            back_to_toc.add_run("🔝 返回目录")
            back_to_toc.paragraph_format.space_after = self.Pt(12)
            
            # 添加分隔线
            doc.add_paragraph("---")
            doc.add_paragraph()
        
        # 添加页脚
        footer = section.footer
        footer_para = footer.add_paragraph()
        footer_para.alignment = self.WD_ALIGN_PARAGRAPH.CENTER
        footer_run = footer_para.add_run("由文档智能总结系统生成")
        footer_run.font.size = self.Pt(9)
        footer_run.font.color.rgb = self.RGBColor(153, 153, 153)
        
        doc.save(str(output_path))
        return output_path
    
    def _add_formatted_summary(self, doc, summary: str):
        """添加格式化的总结内容"""
        lines = summary.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if line.startswith('### '):
                doc.add_heading(line[4:], level=3)
            elif line.startswith('## '):
                doc.add_heading(line[3:], level=3)
            elif line.startswith('# '):
                doc.add_heading(line[2:], level=2)
            elif line.startswith('- '):
                # 列表项
                list_para = doc.add_paragraph(style='List Bullet')
                content = line[2:].replace('**', '')
                list_para.add_run(content)
            else:
                # 普通段落
                para = doc.add_paragraph()
                content = line.replace('**', '')
                # 处理加粗
                if '**' in content:
                    parts = content.split('**')
                    for i, part in enumerate(parts):
                        if i % 2 == 1:  # 奇数位置是加粗内容
                            run = para.add_run(part)
                            run.bold = True
                        else:
                            para.add_run(part)
                else:
                    para.add_run(content)
    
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
        return text
