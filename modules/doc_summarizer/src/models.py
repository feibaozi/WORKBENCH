from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict


class FileStatus(Enum):
    PENDING = "pending"
    EXTRACTING = "extracting"
    EXTRACTED = "extracted"
    CALLING_API = "calling_api"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


FILE_STATUS_DISPLAY = {
    "pending": "待处理",
    "extracting": "提取中",
    "extracted": "已提取",
    "calling_api": "调用API中",
    "completed": "已完成",
    "failed": "失败",
    "skipped": "已跳过"
}


def get_status_display(status_value: str) -> str:
    """获取状态的中文显示文本"""
    return FILE_STATUS_DISPLAY.get(status_value, status_value)


class FileType(Enum):
    PPTX = "pptx"
    PPT = "ppt"
    DOCX = "docx"
    DOC = "doc"
    PDF = "pdf"
    TXT = "txt"
    MD = "md"


@dataclass
class FileItem:
    path: Path
    file_type: FileType
    status: FileStatus = FileStatus.PENDING
    extracted_content: Optional[str] = None
    summary: Optional[str] = None
    error_message: Optional[str] = None
    metadata: Dict = field(default_factory=dict)
    token_usage: Optional[int] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    custom_prompt: Optional[str] = None


@dataclass
class TaskResult:
    total_files: int
    success_count: int
    failed_count: int
    skipped_count: int
    total_tokens: int
    total_time: float
    failed_files: List[FileItem] = field(default_factory=list)
    summary_file_path: Optional[Path] = None
