"""JSON格式输出生成器"""
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict

from models import FileItem, TaskResult


class JSONGenerator:
    """JSON格式生成器"""
    
    def __init__(self):
        pass
    
    def is_available(self) -> bool:
        """检查JSON生成是否可用"""
        return True
    
    def generate_document(self, processed_files: List[FileItem], task_result: TaskResult, output_path: Path, title: str = "文档汇总总结") -> Path:
        """生成JSON文档"""
        result = {
            "title": title,
            "generated_at": datetime.now().isoformat(),
            "statistics": {
                "total_files": task_result.total_files,
                "success_count": task_result.success_count,
                "failed_count": task_result.failed_count,
                "skipped_count": task_result.skipped_count,
                "total_tokens": task_result.total_tokens,
                "total_time": round(task_result.total_time, 2)
            },
            "documents": []
        }
        
        for idx, file in enumerate(processed_files, 1):
            doc_data = {
                "index": idx,
                "filename": self._safe_text(file.path.name),
                "filepath": self._safe_text(str(file.path)),
                "filetype": file.file_type.value.upper(),
                "status": file.status.value,
                "token_usage": file.token_usage or 0,
                "start_time": file.start_time.isoformat() if file.start_time else None,
                "end_time": file.end_time.isoformat() if file.end_time else None,
                "summary": self._safe_text(file.summary) if file.summary else None,
                "error_message": self._safe_text(file.error_message) if file.error_message else None,
                "custom_prompt": self._safe_text(file.custom_prompt) if file.custom_prompt else None
            }
            result["documents"].append(doc_data)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        return output_path
    
    def _safe_text(self, text) -> str:
        """安全处理文本"""
        if text is None:
            return None
        try:
            if isinstance(text, bytes):
                text = text.decode('utf-8', errors='replace')
            elif not isinstance(text, str):
                text = str(text)
        except:
            text = str(text)
        return text
    
    def generate_summary_only(self, processed_files: List[FileItem], output_path: Path) -> Path:
        """只生成总结内容的JSON"""
        summaries = []
        
        for file in processed_files:
            if file.status.value == "已完成" and file.summary:
                summaries.append({
                    "filename": self._safe_text(file.path.name),
                    "summary": self._safe_text(file.summary),
                    "token_usage": file.token_usage or 0
                })
        
        result = {
            "generated_at": datetime.now().isoformat(),
            "count": len(summaries),
            "summaries": summaries
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        return output_path
