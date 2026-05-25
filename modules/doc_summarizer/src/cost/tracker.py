
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime, date
from pathlib import Path
import json
from collections import defaultdict
from .calculator import CostCalculator, CostEstimate
from logger import get_logger

logger = get_logger(__name__)


@dataclass
class UsageRecord:
    id: str
    date: date
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    cost: float
    timestamp: datetime


class CostTracker:
    """用量追踪器"""
    
    def __init__(self, config_dir: Optional[Path] = None):
        if config_dir is None:
            config_dir = Path.home() / ".doc_summarizer"
        self.config_dir = config_dir
        self.data_dir = config_dir / "cost_data"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.records: List[UsageRecord] = []
        self.calculator = CostCalculator(config_dir)
        self._load_records()
    
    def _get_records_file(self, d: date) -> Path:
        """获取指定日期的记录文件"""
        return self.data_dir / f"usage_{d.strftime('%Y_%m')}.json"
    
    def _load_records(self):
        """加载所有记录"""
        self.records = []
        for file in self.data_dir.glob("usage_*.json"):
            try:
                with open(file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for item in data:
                        record = UsageRecord(
                            id=item["id"],
                            date=date.fromisoformat(item["date"]),
                            provider=item["provider"],
                            model=item["model"],
                            input_tokens=item["input_tokens"],
                            output_tokens=item["output_tokens"],
                            cost=item["cost"],
                            timestamp=datetime.fromisoformat(item["timestamp"])
                        )
                        self.records.append(record)
            except Exception as e:
                logger.error(f"Failed to load {file}: {e}")
    
    def _save_records(self):
        """保存记录到文件，按月份分组"""
        records_by_month = defaultdict(list)
        for record in self.records:
            key = record.date.strftime("%Y_%m")
            records_by_month[key].append({
                "id": record.id,
                "date": record.date.isoformat(),
                "provider": record.provider,
                "model": record.model,
                "input_tokens": record.input_tokens,
                "output_tokens": record.output_tokens,
                "cost": record.cost,
                "timestamp": record.timestamp.isoformat()
            })
        
        for month, data in records_by_month.items():
            file = self.data_dir / f"usage_{month}.json"
            with open(file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
    
    def record_usage(
        self,
        provider: str,
        model: str,
        input_tokens: int,
        output_tokens: int
    ) -> UsageRecord:
        """记录用量"""
        estimate = self.calculator.calculate_cost(
            provider=provider,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens
        )
        
        record = UsageRecord(
            id=f"{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}",
            date=date.today(),
            provider=provider,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost=estimate.total_cost,
            timestamp=datetime.now()
        )
        
        self.records.append(record)
        self._save_records()
        logger.info(f"Recorded usage: {input_tokens + output_tokens} tokens, ¥{estimate.total_cost:.4f}")
        
        return record
    
    def get_daily_usage(self, d: Optional[date] = None) -> Dict[str, float]:
        """获取指定日期的用量统计"""
        if d is None:
            d = date.today()
        
        daily_records = [r for r in self.records if r.date == d]
        
        total_cost = sum(r.cost for r in daily_records)
        total_input = sum(r.input_tokens for r in daily_records)
        total_output = sum(r.output_tokens for r in daily_records)
        
        return {
            "date": d,
            "total_cost": total_cost,
            "total_input_tokens": total_input,
            "total_output_tokens": total_output,
            "total_tokens": total_input + total_output,
            "record_count": len(daily_records)
        }
    
    def get_monthly_usage(self, year: int, month: int) -> Dict[str, float]:
        """获取指定月份的用量统计"""
        monthly_records = [
            r for r in self.records
            if r.date.year == year and r.date.month == month
        ]
        
        total_cost = sum(r.cost for r in monthly_records)
        total_input = sum(r.input_tokens for r in monthly_records)
        total_output = sum(r.output_tokens for r in monthly_records)
        
        return {
            "year": year,
            "month": month,
            "total_cost": total_cost,
            "total_input_tokens": total_input,
            "total_output_tokens": total_output,
            "total_tokens": total_input + total_output,
            "record_count": len(monthly_records)
        }
    
    def get_usage_by_provider(self, start_date: Optional[date] = None, end_date: Optional[date] = None) -> Dict[str, Dict]:
        """按供应商统计用量"""
        records = self.records
        if start_date:
            records = [r for r in records if r.date >= start_date]
        if end_date:
            records = [r for r in records if r.date <= end_date]
        
        provider_stats = defaultdict(lambda: {"cost": 0.0, "input_tokens": 0, "output_tokens": 0, "count": 0})
        
        for record in records:
            stats = provider_stats[record.provider]
            stats["cost"] += record.cost
            stats["input_tokens"] += record.input_tokens
            stats["output_tokens"] += record.output_tokens
            stats["count"] += 1
        
        return dict(provider_stats)
    
    def get_usage_by_model(self, provider: Optional[str] = None) -> Dict[str, Dict]:
        """按模型统计用量"""
        records = self.records
        if provider:
            records = [r for r in records if r.provider == provider]
        
        model_stats = defaultdict(lambda: {"cost": 0.0, "input_tokens": 0, "output_tokens": 0, "count": 0})
        
        for record in records:
            stats = model_stats[record.model]
            stats["cost"] += record.cost
            stats["input_tokens"] += record.input_tokens
            stats["output_tokens"] += record.output_tokens
            stats["count"] += 1
        
        return dict(model_stats)
    
    def get_recent_records(self, limit: int = 50) -> List[UsageRecord]:
        """获取最近的记录"""
        return sorted(self.records, key=lambda r: r.timestamp, reverse=True)[:limit]
