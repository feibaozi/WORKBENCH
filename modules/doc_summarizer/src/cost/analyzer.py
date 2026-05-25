
from typing import Dict, List, Optional, Tuple
from datetime import date, timedelta
from pathlib import Path
from .tracker import CostTracker, UsageRecord


class CostAnalyzer:
    """成本分析器"""
    
    def __init__(self, config_dir: Optional[Path] = None):
        self.tracker = CostTracker(config_dir)
    
    def get_daily_trend(self, days: int = 7) -> List[Dict]:
        """获取日用量趋势"""
        result = []
        end_date = date.today()
        
        for i in range(days):
            d = end_date - timedelta(days=days - 1 - i)
            usage = self.tracker.get_daily_usage(d)
            result.append({
                "date": d.isoformat(),
                "cost": usage["total_cost"],
                "tokens": usage["total_tokens"]
            })
        
        return result
    
    def get_model_ranking(self, limit: int = 5) -> List[Dict]:
        """获取模型使用排行"""
        model_stats = self.tracker.get_usage_by_model()
        
        ranked = sorted(
            model_stats.items(),
            key=lambda x: x[1]["cost"],
            reverse=True
        )
        
        return [
            {
                "model": model,
                "cost": stats["cost"],
                "tokens": stats["input_tokens"] + stats["output_tokens"],
                "count": stats["count"]
            }
            for model, stats in ranked[:limit]
        ]
    
    def get_provider_breakdown(self) -> List[Dict]:
        """获取供应商分布"""
        provider_stats = self.tracker.get_usage_by_provider()
        
        total_cost = sum(s["cost"] for s in provider_stats.values())
        
        return [
            {
                "provider": provider,
                "cost": stats["cost"],
                "percentage": (stats["cost"] / total_cost * 100) if total_cost > 0 else 0,
                "tokens": stats["input_tokens"] + stats["output_tokens"]
            }
            for provider, stats in provider_stats.items()
        ]
    
    def get_summary(self) -> Dict:
        """获取综合摘要"""
        today = date.today()
        
        daily = self.tracker.get_daily_usage()
        monthly = self.tracker.get_monthly_usage(today.year, today.month)
        recent = self.tracker.get_recent_records(10)
        
        return {
            "today": {
                "cost": daily["total_cost"],
                "tokens": daily["total_tokens"],
                "count": daily["record_count"]
            },
            "this_month": {
                "cost": monthly["total_cost"],
                "tokens": monthly["total_tokens"],
                "count": monthly["record_count"]
            },
            "recent_count": len(recent)
        }
