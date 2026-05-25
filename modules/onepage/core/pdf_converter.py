import os
import sys


class PDFConverter:
    @staticmethod
    def convert_to_pdf(docx_path, pdf_path=None):
        """将 Word 文档转换为 PDF"""
        if pdf_path is None:
            pdf_path = os.path.splitext(docx_path)[0] + ".pdf"
        
        try:
            # 尝试使用 docx2pdf
            from docx2pdf import convert
            convert(docx_path, pdf_path)
            return True, pdf_path
        except ImportError:
            try:
                # 尝试使用 win32com
                PDFConverter._convert_with_win32com(docx_path, pdf_path)
                return True, pdf_path
            except ImportError:
                return False, "未找到可用的 PDF 转换库，请安装 docx2pdf 或 pywin32"
        except Exception as e:
            return False, str(e)
    
    @staticmethod
    def _convert_with_win32com(docx_path, pdf_path):
        """使用 win32com 转换 PDF（仅 Windows）"""
        import win32com.client
        import pythoncom
        pythoncom.CoInitialize()
        
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        
        try:
            doc = word.Documents.Open(os.path.abspath(docx_path))
            doc.SaveAs(os.path.abspath(pdf_path), FileFormat=17)
            doc.Close()
        finally:
            word.Quit()
            pythoncom.CoUninitialize()
