
"""
Cost Dashboard - 成本分析仪表板
提供成本趋势、模型使用分析等可视化功能
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTabWidget, QComboBox,
    QPushButton, QFrame, QSplitter
)
from PyQt5.QtCore import Qt
from datetime import date, timedelta
from pathlib import Path
from .widgets import ChartWidget, StatsGrid


class CostDashboard(QWidget):
    """
    成本分析仪表板主组件
    """
    
    def __init__(self, config, cost_tracker, history_manager, parent=None):
        super().__init__(parent)
        self.config = config
        self.cost_tracker = cost_tracker
        self.history_manager = history_manager
        self._init_ui()
        self._load_data()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)
        
        # 顶部控制区 - 统计卡片
        self.stats_grid = StatsGrid()
        layout.addWidget(self.stats_grid)
        
        # 时间范围选择
        controls_layout = QHBoxLayout()
        
        time_label = QLabel("查看时间范围：")
        self.time_combo = QComboBox()
        self.time_combo.addItems([
            "近7天", 
            "近30天", 
            "近90天",
            "本月", 
            "全部"
        ])
        self.time_combo.setCurrentIndex(1)  # 默认近30天
        self.time_combo.currentTextChanged.connect(self._on_time_range_changed)
        
        refresh_btn = QPushButton("🔄 刷新")
        refresh_btn.clicked.connect(self._load_data)
        
        controls_layout.addWidget(time_label)
        controls_layout.addWidget(self.time_combo)
        controls_layout.addStretch()
        controls_layout.addWidget(refresh_btn)
        layout.addLayout(controls_layout)
        
        # 图表区域
        tabs = QTabWidget()
        
        # 成本趋势页
        trend_tab = QWidget()
        trend_layout = QVBoxLayout()
        
        self.cost_trend_chart = ChartWidget("📈 成本趋势")
        self.token_trend_chart = ChartWidget("🔢 Token使用趋势")
        
        # 使用分割器
        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(self.cost_trend_chart)
        splitter.addWidget(self.token_trend_chart)
        
        trend_layout.addWidget(splitter)
        trend_tab.setLayout(trend_layout)
        tabs.addTab(trend_tab, "📊 成本趋势")
        
        # 模型使用分析页
        model_tab = QWidget()
        model_layout = QVBoxLayout()
        
        self.model_cost_chart = ChartWidget("💸 各模型成本")
        self.model_token_chart = ChartWidget("🔢 各模型Token使用")
        
        model_splitter = QSplitter(Qt.Vertical)
        model_splitter.addWidget(self.model_cost_chart)
        model_splitter.addWidget(self.model_token_chart)
        
        model_layout.addWidget(model_splitter)
        model_tab.setLayout(model_layout)
        tabs.addTab(model_tab, "🤖 模型分析")
        
        layout.addWidget(tabs, stretch=1)
        
        self.setLayout(layout)
    
    def _load_data(self):
        """加载并显示数据"""
        self._update_stats()
        self._update_trend_charts()
        self._update_model_charts()
    
    def _get_time_range(self):
        """获取选择的时间范围"""
        text = self.time_combo.currentText()
        end_date = date.today()
        
        if text == "近7天":
            days = 7
            start_date = end_date - timedelta(days=days)
        elif text == "近30天":
            days = 30
            start_date = end_date - timedelta(days=days)
        elif text == "近90天":
            days = 90
            start_date = end_date - timedelta(days=days)
        elif text == "本月":
            start_date = date(end_date.year, end_date.month, 1)
        else:  # 全部
            start_date = date(2000, 1, 1)
        
        return start_date, end_date
    
    def _update_stats(self):
        """更新统计卡片"""
        stats = []
        
        # 获取数据
        start_date, end_date = self._get_time_range()
        records = self._get_records_in_range(start_date, end_date)
        
        # 计算统计
        total_cost = sum(r.cost for r in records)
        total_tokens = sum(r.input_tokens + r.output_tokens for r in records)
        total_calls = len(records)
        
        # 获取预算信息
        daily_status, daily_used, daily_budget = self._get_budget_status()
        
        stats.append({
            'title': '总费用',
            'value': f'¥{total_cost:.2f}',
            'color': '#4CAF50'
        })
        
        stats.append({
            'title': '总Token',
            'value': self._format_token_count(total_tokens),
            'color': '#2196F3'
        })
        
        stats.append({
            'title': '今日使用',
            'value': f'¥{daily_used:.2f}',
            'subtitle': f'预算: ¥{daily_budget:.2f}',
            'color': '#FF9800'
        })
        
        stats.append({
            'title': '调用次数',
            'value': total_calls,
            'color': '#9C27B0'
        })
        
        self.stats_grid.set_stats(stats)
    
    def _update_trend_charts(self):
        """更新趋势图表"""
        start_date, end_date = self._get_time_range()
        days = (end_date - start_date).days + 1
        
        # 按天聚合数据
        daily_data = {}
        for i in range(days):
            current_date = start_date + timedelta(days=i)
            date_str = current_date.isoformat()
            daily_data[date_str] = {'cost': 0, 'tokens': 0}
        
        records = self._get_records_in_range(start_date, end_date)
        for r in records:
            date_str = r.date.isoformat()
            if date_str in daily_data:
                daily_data[date_str]['cost'] += r.cost
                daily_data[date_str]['tokens'] += r.input_tokens + r.output_tokens
        
        # 准备图表数据
        dates = list(daily_data.keys())
        dates.sort()
        
        costs = [daily_data[d]['cost'] for d in dates]
        tokens = [daily_data[d]['tokens'] for d in dates]
        
        # 格式化日期显示
        if len(dates) > 10:
            display_dates = [d[-5:] for d in dates]
        else:
            display_dates = dates
        
        # 绘制成本趋势
        self.cost_trend_chart.plot_trend(
            display_dates, costs, "日期", "费用 (元)", 
            "每日成本趋势", color="#2196F3"
        )
        
        # 绘制Token使用趋势
        self.token_trend_chart.plot_trend(
            display_dates, tokens, "日期", "Token",
            "每日Token使用", color="#4CAF50"
        )
    
    def _update_model_charts(self):
        """更新模型分析图表"""
        start_date, end_date = self._get_time_range()
        records = self._get_records_in_range(start_date, end_date)
        
        # 按模型统计
        model_stats = {}
        for r in records:
            key = f"{r.provider}/{r.model}"
            if key not in model_stats:
                model_stats[key] = {'cost': 0, 'tokens': 0}
            model_stats[key]['cost'] += r.cost
            model_stats[key]['tokens'] += r.input_tokens + r.output_tokens
        
        # 排序（按成本降序）
        sorted_models = sorted(model_stats.items(), key=lambda x: x[1]['cost'], reverse=True)
        top_models = sorted_models[:10]  # 取前10
        
        if not top_models:
            return
        
        models = []
        costs = []
        tokens_list = []
        
        for model, data in top_models:
            # 简化模型名称（只保留最后一部分）
            short_model = model.split('/')[-1][:20]
            if len(short_model) == 20:
                short_model += "..."
            models.append(short_model)
            costs.append(round(data['cost'], 2))
            tokens_list.append(data['tokens'])
        
        # 绘制成本图表
        self.model_cost_chart.plot_bar(
            models, costs, "模型", "费用 (元)",
            "各模型成本"
        )
        
        # 绘制Token图表
        self.model_token_chart.plot_bar(
            models, tokens_list, "模型", "Token",
            "各模型Token使用"
        )
    
    def _get_records_in_range(self, start_date, end_date):
        """获取指定日期范围内的记录"""
        all_records = self.cost_tracker.get_recent_records(limit=10000)  # 足够大的数量
        filtered = [
            r for r in all_records
            if start_date <= r.date <= end_date
        ]
        return filtered
    
    def _get_budget_status(self):
        """获取预算状态（直接调用budget manager）"""
        from cost import BudgetManager
        budget_manager = BudgetManager()
        return budget_manager.get_daily_status()
    
    def _format_token_count(self, count):
        """格式化Token数量显示"""
        if count >= 1000000:
            return f"{count / 1000000:.1f}M"
        elif count >= 1000:
            return f"{count / 1000:.1f}K"
        return f"{count}"
    
    def _on_time_range_changed(self, text):
        """时间范围改变时刷新"""
        self._load_data()
