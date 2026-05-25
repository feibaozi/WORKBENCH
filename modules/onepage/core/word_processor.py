from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn
import re
import os


class WordProcessor:
    def __init__(self):
        self.document = None
        self.placeholder_pattern = r'\{(\w+)\}'
    
    def open_file(self, file_path):
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        self.document = Document(file_path)
        return self.find_placeholders()
    
    def find_placeholders(self):
        placeholders = set()
        
        for paragraph in self.document.paragraphs:
            matches = re.findall(self.placeholder_pattern, paragraph.text)
            placeholders.update(matches)
        
        for table in self.document.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        matches = re.findall(self.placeholder_pattern, paragraph.text)
                        placeholders.update(matches)
        
        for section in self.document.sections:
            header = section.header
            for paragraph in header.paragraphs:
                matches = re.findall(self.placeholder_pattern, paragraph.text)
                placeholders.update(matches)
            
            footer = section.footer
            for paragraph in footer.paragraphs:
                matches = re.findall(self.placeholder_pattern, paragraph.text)
                placeholders.update(matches)
        
        return list(placeholders)
    
    def replace_placeholders(self, data):
        if self.document is None:
            raise Exception("请先打开Word文件")
        
        for key, value in data.items():
            placeholder = f'{{{key}}}'
            
            for paragraph in self.document.paragraphs:
                self._replace_in_paragraph(paragraph, placeholder, str(value))
            
            for table in self.document.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for paragraph in cell.paragraphs:
                            self._replace_in_paragraph(paragraph, placeholder, str(value))
            
            for section in self.document.sections:
                header = section.header
                for paragraph in header.paragraphs:
                    self._replace_in_paragraph(paragraph, placeholder, str(value))
                
                footer = section.footer
                for paragraph in footer.paragraphs:
                    self._replace_in_paragraph(paragraph, placeholder, str(value))
    
    def _replace_in_paragraph(self, paragraph, placeholder, replacement):
        if placeholder not in paragraph.text:
            return
        
        replaced = False
        for run in paragraph.runs:
            if placeholder in run.text:
                run.text = run.text.replace(placeholder, replacement)
                replaced = True
        
        if not replaced:
            self._replace_text_in_xml(paragraph, placeholder, replacement)
    
    def _replace_text_in_xml(self, paragraph, placeholder, replacement):
        """在 XML 文本节点层面替换占位符，保留图片等非文本元素"""
        nsmap = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        t_elements = paragraph._element.findall('.//w:t', nsmap)
        
        texts = [t.text or '' for t in t_elements]
        plen = len(placeholder)
        
        pos = 0
        while True:
            combined = ''.join(texts)
            pos = combined.find(placeholder, pos)
            if pos == -1:
                break
            
            p_start = pos
            p_end = pos + plen
            replacement_placed = False
            
            current_pos = 0
            for i, t_elem in enumerate(t_elements):
                t_start = current_pos
                t_end = current_pos + len(texts[i])
                
                if t_start < p_end and t_end > p_start:
                    local_start = max(0, p_start - t_start)
                    local_end = min(len(texts[i]), p_end - t_start)
                    
                    before = texts[i][:local_start]
                    after = texts[i][local_end:]
                    
                    if not replacement_placed:
                        texts[i] = before + replacement + after
                        replacement_placed = True
                    else:
                        texts[i] = before + after
                
                current_pos = t_end
            
            pos = p_start + len(replacement)
        
        for i, t_elem in enumerate(t_elements):
            if texts[i] == '':
                t_elem.text = None
            else:
                t_elem.text = texts[i]
    
    def save(self, output_path):
        if self.document is None:
            raise Exception("请先打开Word文件")
        
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        self.document.save(output_path)
    
    def close(self):
        self.document = None
