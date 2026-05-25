
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime
from pathlib import Path
import json
from .models import get_connection, init_database
from logger import get_logger

logger = get_logger(__name__)


@dataclass
class HistoryRecord:
    id: Optional[int] = None
    file_path: str = ""
    file_name: str = ""
    file_type: str = ""
    status: str = ""
    summary: Optional[str] = None
    error_message: Optional[str] = None
    token_usage: int = 0
    model: Optional[str] = None
    provider: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    custom_prompt: Optional[str] = None
    config_json: Optional[str] = None
    output_path: Optional[str] = None
    created_at: Optional[str] = None


class HistoryManager:
    """历史记录管理器"""
    
    def __init__(self):
        init_database()
    
    def add_record(self, record: HistoryRecord) -> int:
        """添加记录"""
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO processing_history 
            (file_path, file_name, file_type, status, summary, error_message, 
             token_usage, model, provider, start_time, end_time, 
             custom_prompt, config_json, output_path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            record.file_path,
            record.file_name,
            record.file_type,
            record.status,
            record.summary,
            record.error_message,
            record.token_usage,
            record.model,
            record.provider,
            record.start_time,
            record.end_time,
            record.custom_prompt,
            record.config_json,
            record.output_path
        ))
        
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.info(f"Added history record: {record_id} - {record.file_name}")
        return record_id
    
    def get_record(self, record_id: int) -> Optional[HistoryRecord]:
        """获取单条记录"""
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM processing_history WHERE id = ?
        """, (record_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return self._row_to_record(row)
        return None
    
    def list_records(
        self,
        status: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
        search: Optional[str] = None
    ) -> List[HistoryRecord]:
        """列出记录"""
        conn = get_connection()
        cursor = conn.cursor()
        
        query = "SELECT * FROM processing_history"
        params = []
        conditions = []
        
        if status:
            conditions.append("status = ?")
            params.append(status)
        
        if search:
            conditions.append("(file_name LIKE ? OR summary LIKE ?)")
            params.extend([f"%{search}%", f"%{search}%"])
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        return [self._row_to_record(row) for row in rows]
    
    def delete_record(self, record_id: int) -> bool:
        """删除记录"""
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM processing_history WHERE id = ?", (record_id,))
        deleted = cursor.rowcount > 0
        
        conn.commit()
        conn.close()
        
        if deleted:
            logger.info(f"Deleted history record: {record_id}")
        
        return deleted
    
    def delete_all_records(self) -> int:
        """清空所有记录"""
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM processing_history")
        count = cursor.rowcount
        
        conn.commit()
        conn.close()
        
        logger.info(f"Deleted all history records: {count}")
        return count
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        conn = get_connection()
        cursor = conn.cursor()
        
        # 总记录数
        cursor.execute("SELECT COUNT(*) FROM processing_history")
        total = cursor.fetchone()[0]
        
        # 成功数
        cursor.execute("SELECT COUNT(*) FROM processing_history WHERE status = 'completed'")
        success = cursor.fetchone()[0]
        
        # 失败数
        cursor.execute("SELECT COUNT(*) FROM processing_history WHERE status = 'failed'")
        failed = cursor.fetchone()[0]
        
        # 总token数
        cursor.execute("SELECT COALESCE(SUM(token_usage), 0) FROM processing_history")
        total_tokens = cursor.fetchone()[0]
        
        # 最常用模型
        cursor.execute("""
            SELECT model, COUNT(*) as count 
            FROM processing_history 
            WHERE model IS NOT NULL
            GROUP BY model 
            ORDER BY count DESC 
            LIMIT 1
        """)
        row = cursor.fetchone()
        top_model = row[0] if row else None
        
        conn.close()
        
        return {
            "total": total,
            "success": success,
            "failed": failed,
            "skipped": total - success - failed,
            "total_tokens": total_tokens,
            "top_model": top_model
        }
    
    def _row_to_record(self, row) -> HistoryRecord:
        """将数据库行转换为记录对象"""
        return HistoryRecord(
            id=row["id"],
            file_path=row["file_path"],
            file_name=row["file_name"],
            file_type=row["file_type"],
            status=row["status"],
            summary=row["summary"],
            error_message=row["error_message"],
            token_usage=row["token_usage"],
            model=row["model"],
            provider=row["provider"],
            start_time=row["start_time"],
            end_time=row["end_time"],
            custom_prompt=row["custom_prompt"],
            config_json=row["config_json"],
            output_path=row["output_path"],
            created_at=row["created_at"]
        )
