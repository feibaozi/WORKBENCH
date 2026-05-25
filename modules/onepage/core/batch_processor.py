from PyQt5.QtCore import QThread, pyqtSignal
from .word_processor import WordProcessor
from .pdf_converter import PDFConverter
import os


class BatchProcessor(QThread):
    progress_updated = pyqtSignal(int, str)
    finished = pyqtSignal(bool, str)
    
    def __init__(self, excel_path, word_templates, output_dir, data_manager=None, 
                 output_format="docx", filename_template="{template_name}_{index}", parent=None):
        super().__init__(parent)
        self.excel_path = excel_path
        # word_templates 现在是字典列表：{"path": 路径, "display_name": 显示名称, "original_name": 原始文件名}
        self.word_templates = word_templates
        self.output_dir = output_dir
        self.data_manager = data_manager
        self.output_format = output_format
        self.filename_template = filename_template
        self._is_running = True
    
    def run(self):
        try:
            data_rows = []
            headers = []
            
            if self.data_manager:
                headers = self.data_manager.get_headers()
                data_rows = self.data_manager.get_data()
            else:
                from .excel_parser import ExcelParser
                excel_parser = ExcelParser()
                sheet_names = excel_parser.open_file(self.excel_path)
                excel_parser.select_sheet(sheet_names[0])
                headers = excel_parser.get_headers()
                data_rows = excel_parser.get_data()
                excel_parser.close()
            
            total = len(data_rows) * len(self.word_templates)
            current = 0
            
            for row_idx, data in enumerate(data_rows):
                for template_info in self.word_templates:
                    if not self._is_running:
                        return
                    
                    word_path = template_info["path"]
                    
                    try:
                        processor = WordProcessor()
                        processor.open_file(word_path)
                        processor.replace_placeholders(data)
                        
                        # 生成文件名
                        output_filename = self._generate_filename(template_info, row_idx, data)
                        
                        # 保存 Word 文档
                        word_output_path = os.path.join(self.output_dir, output_filename + ".docx")
                        processor.save(word_output_path)
                        processor.close()
                        
                        # 如果需要 PDF 格式，进行转换
                        if self.output_format.lower() in ["pdf", "both"]:
                            pdf_output_path = os.path.join(self.output_dir, output_filename + ".pdf")
                            success, result = PDFConverter.convert_to_pdf(word_output_path, pdf_output_path)
                            if success:
                                self.progress_updated.emit(
                                    int(((current + 1) / total) * 100), 
                                    f"PDF生成成功: {output_filename}.pdf"
                                )
                            else:
                                self.progress_updated.emit(
                                    int(((current + 1) / total) * 100), 
                                    f"PDF生成失败: {result}"
                                )
                        
                        # 如果只需要 PDF，删除 Word
                        if self.output_format.lower() == "pdf":
                            os.remove(word_output_path)
                        
                        current += 1
                        progress = int((current / total) * 100)
                        
                        if self.output_format.lower() == "docx":
                            self.progress_updated.emit(progress, f"处理完成: {output_filename}.docx")
                        elif self.output_format.lower() == "both":
                            self.progress_updated.emit(progress, f"处理完成: {output_filename}.docx + .pdf")
                    
                    except Exception as e:
                        current += 1
                        progress = int((current / total) * 100)
                        self.progress_updated.emit(progress, f"处理失败: {template_info.get('display_name', os.path.basename(word_path))} - {str(e)}")
            
            self.finished.emit(True, f"批量处理完成！共处理 {current} 个文件")
        
        except Exception as e:
            self.finished.emit(False, f"处理出错: {str(e)}")
    
    def _generate_filename(self, template_info, index, data):
        """根据模板信息生成文件名，优先使用display_name中的占位符"""
        print("=== 文件名生成调试信息 ===")
        print(f"模板信息: {template_info}")
        print(f"参数数据: {data}")
        
        # 获取用于文件名的基础名称 - 优先使用 display_name（用户设置的，有占位符）
        base_name = None
        if "display_name" in template_info and template_info["display_name"]:
            # 优先使用 display_name（带占位符）
            base_name = os.path.splitext(template_info["display_name"])[0]
            print(f"使用 display_name 作为基础: {base_name}")
        elif "original_name" in template_info and template_info["original_name"]:
            # 其次使用原始文件名
            base_name = os.path.splitext(template_info["original_name"])[0]
            print(f"使用 original_name 作为基础: {base_name}")
        else:
            # 最后回退到路径中的文件名
            base_name = os.path.splitext(os.path.basename(template_info["path"]))[0]
            print(f"使用路径中的文件名作为基础: {base_name}")
        
        # 策略：总是先用原始文件名尝试替换，这样更直接！
        filename = base_name
        print(f"初始文件名: {filename}")
        
        # 替换内置占位符
        filename = filename.replace("{template_name}", base_name)
        filename = filename.replace("{index}", str(index + 1))
        print(f"替换内置占位符后: {filename}")
        
        # 替换数据字段
        print("开始替换数据字段:")
        for key, value in data.items():
            placeholder = "{" + key + "}"
            print(f"  占位符 {placeholder} → 值 '{value}'")
            filename = filename.replace(placeholder, str(value))
        
        # 检查替换后文件名是否有变化，如果没有，就用配置模板
        if filename == base_name:
            print("原始文件名没有被替换，尝试使用配置模板")
            filename = self.filename_template
            filename = filename.replace("{template_name}", base_name)
            filename = filename.replace("{index}", str(index + 1))
            for key, value in data.items():
                placeholder = "{" + key + "}"
                filename = filename.replace(placeholder, str(value))
        
        # 移除不合法的文件名字符
        filename = self._sanitize_filename(filename)
        print(f"最终文件名: {filename}")
        print("===========================")
        
        return filename
    
    def _has_placeholders(self, filename, data):
        """检查文件名是否包含任何数据占位符"""
        # 检查内置占位符
        if "{template_name}" in filename or "{index}" in filename:
            return True
        
        # 检查数据占位符
        for key in data.keys():
            placeholder = "{" + key + "}"
            if placeholder in filename:
                return True
        
        return False
    
    def _sanitize_filename(self, filename):
        """清理文件名，确保符合文件系统要求"""
        # 移除或替换不合法的文件名字符
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        
        # 确保文件名不为空
        if not filename or filename.strip() == '':
            filename = "output"
        
        # 移除首尾空格和换行
        filename = filename.strip()
        
        return filename
    
    def stop(self):
        self._is_running = False
