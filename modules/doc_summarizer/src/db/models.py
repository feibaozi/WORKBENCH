
import sqlite3
from pathlib import Path
from typing import Optional
from logger import get_logger

logger = get_logger(__name__)


def get_db_path() -> Path:
    """获取数据库文件路径"""
    data_dir = Path.home() / ".doc_summarizer" / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "history.db"


def init_database():
    """初始化数据库"""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 创建处理历史表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS processing_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT NOT NULL,
            file_name TEXT NOT NULL,
            file_type TEXT NOT NULL,
            status TEXT NOT NULL,
            summary TEXT,
            error_message TEXT,
            token_usage INTEGER DEFAULT 0,
            model TEXT,
            provider TEXT,
            start_time TEXT,
            end_time TEXT,
            custom_prompt TEXT,
            config_json TEXT,
            output_path TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 创建索引
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_history_date ON processing_history(created_at)
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_history_status ON processing_history(status)
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_history_provider ON processing_history(provider)
    """)
    
    conn.commit()
    conn.close()
    logger.info("Database initialized")


def get_connection():
    """获取数据库连接"""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn
