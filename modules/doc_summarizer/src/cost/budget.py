
from dataclasses import dataclass
from typing import Optional, Callable
from datetime import date, datetime
from enum import Enum
from pathlib import Path
import json
from .tracker import CostTracker
from logger import get_logger

logger = get_logger(__name__)


class BudgetStatus(Enum):
    OK = "ok"
    WARNING = "warning"
    EXCEEDED = "exceeded"


@dataclass
class BudgetConfig:
    daily_budget: float = 10.0
    monthly_budget: float = 100.0
    warning_threshold: float = 80.0  # 百分比
    pause_on_over: bool = True


class BudgetManager:
    """预算管理器"""
    
    def __init__(self, config_dir: Optional[Path] = None):
        if config_dir is None:
            config_dir = Path.home() / ".doc_summarizer"
        self.config_dir = config_dir
        self.config_file = config_dir / "budget_config.json"
        self.tracker = CostTracker(config_dir)
        self.config = BudgetConfig()
        self.warning_callbacks: list = []
        self._load_config()
    
    def _load_config(self):
        """加载预算配置"""
        if self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.config = BudgetConfig(
                        daily_budget=data.get("daily_budget", 10.0),
                        monthly_budget=data.get("monthly_budget", 100.0),
                        warning_threshold=data.get("warning_threshold", 80.0),
                        pause_on_over=data.get("pause_on_over", True)
                    )
            except Exception as e:
                logger.error(f"Failed to load budget config: {e}")
    
    def _save_config(self):
        """保存预算配置"""
        data = {
            "daily_budget": self.config.daily_budget,
            "monthly_budget": self.config.monthly_budget,
            "warning_threshold": self.config.warning_threshold,
            "pause_on_over": self.config.pause_on_over
        }
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def update_config(
        self,
        daily_budget: Optional[float] = None,
        monthly_budget: Optional[float] = None,
        warning_threshold: Optional[float] = None,
        pause_on_over: Optional[bool] = None
    ):
        """更新预算配置"""
        if daily_budget is not None:
            self.config.daily_budget = daily_budget
        if monthly_budget is not None:
            self.config.monthly_budget = monthly_budget
        if warning_threshold is not None:
            self.config.warning_threshold = warning_threshold
        if pause_on_over is not None:
            self.config.pause_on_over = pause_on_over
        self._save_config()
        logger.info("Budget config updated")
    
    def get_daily_status(self) -> tuple[BudgetStatus, float, float]:
        """获取今日预算状态"""
        daily_usage = self.tracker.get_daily_usage()
        current = daily_usage["total_cost"]
        budget = self.config.daily_budget
        percentage = (current / budget * 100) if budget > 0 else 0
        
        if percentage >= 100:
            status = BudgetStatus.EXCEEDED
        elif percentage >= self.config.warning_threshold:
            status = BudgetStatus.WARNING
        else:
            status = BudgetStatus.OK
        
        return status, current, budget
    
    def get_monthly_status(self) -> tuple[BudgetStatus, float, float]:
        """获取本月预算状态"""
        today = date.today()
        monthly_usage = self.tracker.get_monthly_usage(today.year, today.month)
        current = monthly_usage["total_cost"]
        budget = self.config.monthly_budget
        percentage = (current / budget * 100) if budget > 0 else 0
        
        if percentage >= 100:
            status = BudgetStatus.EXCEEDED
        elif percentage >= self.config.warning_threshold:
            status = BudgetStatus.WARNING
        else:
            status = BudgetStatus.OK
        
        return status, current, budget
    
    def can_proceed(self, estimated_cost: float) -> tuple[bool, str]:
        """检查是否可以继续处理（考虑预算）"""
        daily_status, daily_current, daily_budget = self.get_daily_status()
        monthly_status, monthly_current, monthly_budget = self.get_monthly_status()
        
        # 检查加上预估后是否超预算
        new_daily = daily_current + estimated_cost
        new_monthly = monthly_current + estimated_cost
        
        daily_ok = new_daily <= daily_budget or not self.config.pause_on_over
        monthly_ok = new_monthly <= monthly_budget or not self.config.pause_on_over
        
        if not daily_ok or not monthly_ok:
            msg = []
            if not daily_ok:
                msg.append(f"日预算将超出（¥{daily_current:.2f} + ¥{estimated_cost:.2f} > ¥{daily_budget:.2f}）")
            if not monthly_ok:
                msg.append(f"月预算将超出（¥{monthly_current:.2f} + ¥{estimated_cost:.2f} > ¥{monthly_budget:.2f}）")
            return False, "；".join(msg)
        
        # 检查是否接近警告线
        warnings = []
        daily_percent = (new_daily / daily_budget * 100) if daily_budget > 0 else 0
        monthly_percent = (new_monthly / monthly_budget * 100) if monthly_budget > 0 else 0
        
        if daily_percent >= self.config.warning_threshold:
            warnings.append(f"日预算已使用 {daily_percent:.0f}%")
        if monthly_percent >= self.config.warning_threshold:
            warnings.append(f"月预算已使用 {monthly_percent:.0f}%")
        
        if warnings:
            self._trigger_warning(warnings)
        
        return True, ""
    
    def add_warning_callback(self, callback: Callable):
        """添加警告回调"""
        self.warning_callbacks.append(callback)
    
    def _trigger_warning(self, warnings: list):
        """触发警告"""
        for callback in self.warning_callbacks:
            try:
                callback(warnings)
            except Exception as e:
                logger.error(f"Warning callback failed: {e}")
