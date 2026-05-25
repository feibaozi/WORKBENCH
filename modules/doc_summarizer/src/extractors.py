from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Optional, Tuple
import chardet

from models import FileType


class BaseExtractor(ABC):
    @abstractmethod
    def extract(self, file_path: Path) -> str:
        pass

    @abstractmethod
    def get_metadata(self, file_path: Path) -> Dict:
        pass

    def extract_with_fallback(self, file_path: Path) -> Tuple[str, str]:
        """带降级策略的提取方法，返回(内容, 使用的引擎)"""
        try:
            result = self.extract(file_path)
            return result, type(self).__name__
        except Exception as e:
            return f"提取失败: {str(e)}", f"{type(self).__name__}(失败)"


class PPTExtractor(BaseExtractor):
    def extract(self, file_path: Path) -> str:
        from pptx import Presentation
        prs = Presentation(str(file_path))
        text_parts = []

        for slide_idx, slide in enumerate(prs.slides, 1):
            slide_text = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_text.append(shape.text.strip())
            if slide_text:
                text_parts.append(f"--- 第{slide_idx}页 ---\n" + "\n".join(slide_text))

        return "\n\n".join(text_parts)

    def get_metadata(self, file_path: Path) -> Dict:
        from pptx import Presentation
        prs = Presentation(str(file_path))
        return {
            "page_count": len(prs.slides),
            "file_size": file_path.stat().st_size
        }


class WordExtractor(BaseExtractor):
    def extract(self, file_path: Path) -> str:
        from docx import Document
        doc = Document(str(file_path))
        text_parts = []

        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text.strip())

        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_text:
                    text_parts.append(" | ".join(row_text))

        return "\n\n".join(text_parts)

    def get_metadata(self, file_path: Path) -> Dict:
        from docx import Document
        doc = Document(str(file_path))
        return {
            "paragraph_count": len(doc.paragraphs),
            "file_size": file_path.stat().st_size
        }


class PDFExtractor(BaseExtractor):
    """增强版PDF提取器，支持多引擎和OCR"""
    
    def __init__(self):
        self.engines = [
            self._extract_with_pdfplumber,
            self._extract_with_pypdf2,
            self._extract_with_pdfminer,
        ]
        self.ocr_available = self._check_ocr_available()
    
    def _check_ocr_available(self) -> bool:
        """检查OCR是否可用"""
        try:
            import pytesseract
            from pdf2image import convert_from_path
            return True
        except ImportError:
            return False
    
    def _extract_with_pdfplumber(self, file_path: Path) -> str:
        """使用pdfplumber提取PDF文本"""
        import pdfplumber
        text_parts = []
        
        with pdfplumber.open(str(file_path)) as pdf:
            for page_idx, page in enumerate(pdf.pages, 1):
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    text_parts.append(f"--- 第{page_idx}页 ---\n{page_text.strip()}")
        
        result = "\n\n".join(text_parts)
        if not result.strip():
            raise ValueError("pdfplumber未能提取到文本")
        return result
    
    def _extract_with_pypdf2(self, file_path: Path) -> str:
        """使用PyPDF2提取PDF文本"""
        try:
            from PyPDF2 import PdfReader
        except ImportError:
            raise ImportError("PyPDF2未安装")
        
        text_parts = []
        with open(file_path, 'rb') as f:
            reader = PdfReader(f)
            for page_idx, page in enumerate(reader.pages, 1):
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    text_parts.append(f"--- 第{page_idx}页 ---\n{page_text.strip()}")
        
        result = "\n\n".join(text_parts)
        if not result.strip():
            raise ValueError("PyPDF2未能提取到文本")
        return result
    
    def _extract_with_pdfminer(self, file_path: Path) -> str:
        """使用pdfminer提取PDF文本"""
        try:
            from pdfminer.high_level import extract_text
        except ImportError:
            raise ImportError("pdfminer.six未安装")
        
        text = extract_text(str(file_path))
        if not text or not text.strip():
            raise ValueError("pdfminer未能提取到文本")
        
        return text
    
    def _extract_with_ocr(self, file_path: Path) -> str:
        """使用OCR提取扫描件PDF文本"""
        if not self.ocr_available:
            raise ImportError("OCR依赖未安装(pytesseract, pdf2image)")
        
        import pytesseract
        from pdf2image import convert_from_path
        
        text_parts = []
        try:
            images = convert_from_path(str(file_path))
            for page_idx, image in enumerate(images, 1):
                page_text = pytesseract.image_to_string(image, lang='chi_sim+eng')
                if page_text and page_text.strip():
                    text_parts.append(f"--- 第{page_idx}页 ---\n{page_text.strip()}")
            
            result = "\n\n".join(text_parts)
            if not result.strip():
                raise ValueError("OCR未能提取到文本")
            return result
        except Exception as e:
            raise ValueError(f"OCR处理失败: {str(e)}")
    
    def extract(self, file_path: Path) -> str:
        """提取PDF文本，自动尝试多种引擎"""
        errors = []
        
        # 首先尝试所有文本提取引擎
        for engine in self.engines:
            try:
                result = engine(file_path)
                if result and result.strip():
                    return result
            except Exception as e:
                errors.append(f"{engine.__name__}: {str(e)}")
        
        # 如果文本提取都失败，尝试OCR
        if self.ocr_available:
            try:
                return self._extract_with_ocr(file_path)
            except Exception as e:
                errors.append(f"OCR: {str(e)}")
        
        raise Exception(f"所有提取引擎均失败: {'; '.join(errors)}")

    def get_metadata(self, file_path: Path) -> Dict:
        """获取PDF元数据"""
        page_count = 0
        
        # 尝试多种方式获取页数
        methods = [
            self._get_pages_pdfplumber,
            self._get_pages_pypdf2,
        ]
        
        for method in methods:
            try:
                page_count = method(file_path)
                break
            except:
                pass
        
        return {
            "page_count": page_count,
            "file_size": file_path.stat().st_size,
            "ocr_available": self.ocr_available
        }
    
    def _get_pages_pdfplumber(self, file_path: Path) -> int:
        import pdfplumber
        with pdfplumber.open(str(file_path)) as pdf:
            return len(pdf.pages)
    
    def _get_pages_pypdf2(self, file_path: Path) -> int:
        from PyPDF2 import PdfReader
        with open(file_path, 'rb') as f:
            reader = PdfReader(f)
            return len(reader.pages)


class TXTExtractor(BaseExtractor):
    def extract(self, file_path: Path) -> str:
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            encoding_info = chardet.detect(raw_data)
            detected_encoding = encoding_info.get('encoding')
            confidence = encoding_info.get('confidence', 0)

        # 优先尝试检测到的编码（如果置信度较高）
        encodings_to_try = []
        if detected_encoding and confidence > 0.7:
            encodings_to_try.append(detected_encoding)
        
        # 常见中文编码的完整尝试列表
        common_encodings = [
            'utf-8-sig', 'utf-8', 'gb18030', 'gbk', 'gb2312', 'big5',
            'utf-16-le', 'utf-16-be', 'latin-1'
        ]
        
        # 合并编码列表并去重
        for enc in common_encodings:
            if enc not in encodings_to_try:
                encodings_to_try.append(enc)

        # 尝试各种编码
        last_error = None
        for encoding in encodings_to_try:
            try:
                with open(file_path, 'r', encoding=encoding, errors='strict') as f:
                    content = f.read()
                return content
            except (UnicodeDecodeError, LookupError) as e:
                last_error = e
                continue
        
        # 如果所有编码都失败了，使用带容错的 utf-8
        try:
            with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                return f.read()
        except Exception as e:
            raise Exception(f"无法读取文件编码: {str(last_error or e)}")

    def get_metadata(self, file_path: Path) -> Dict:
        return {
            "file_size": file_path.stat().st_size
        }


class MDExtractor(TXTExtractor):
    pass


_extractor_map = {
    FileType.PPTX: PPTExtractor,
    FileType.PPT: PPTExtractor,
    FileType.DOCX: WordExtractor,
    FileType.DOC: WordExtractor,
    FileType.PDF: PDFExtractor,
    FileType.TXT: TXTExtractor,
    FileType.MD: MDExtractor,
}


def get_extractor(file_type: FileType) -> BaseExtractor:
    extractor_class = _extractor_map.get(file_type)
    if not extractor_class:
        raise ValueError(f"不支持的文件类型: {file_type}")
    return extractor_class()
