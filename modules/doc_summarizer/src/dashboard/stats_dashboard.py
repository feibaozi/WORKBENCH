
"""
Stats Dashboard - 统计报告页面
提供处理量、成功率等统计分析
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTabWidget,
    QComboBox, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QFrame
)
from PyQt5.QtCore import Qt
from datetime import date, timedelta
from .widgets import ChartWidget, StatsGrid


class StatsDashboard(QWidget):
    """
    统计报告仪表板
    """
    
    def __init__(self, config, history_manager, parent=None):
        super().__init__(parent)
        self.config = config
        self.history_manager = history_manager
        self._init_ui()
        self._load_data()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)
        
        # 统计卡片
        self.stats_grid = StatsGrid()
        layout.addWidget(self.stats_grid)
        
        # 控制区
        controls_layout = QHBoxLayout()
        
        time_label = QLabel("查看统计：")
        self.time_combo = QComboBox()
        self.time_combo.addItems([
            "今日",
            "本周",
            "本月",
            "全部"
        ])
        self.time_combo.currentTextChanged.connect(self._load_data)
        
        refresh_btn = QPushButton("🔄 刷新")
        refresh_btn.clicked.connect(self._load_data)
        
        controls_layout.addWidget(time_label)
        controls_layout.addWidget(self.time_combo)
        controls_layout.addStretch()
        controls_layout.addWidget(refresh_btn)
        layout.addLayout(controls_layout)
        
        # 标签页
        tabs = QTabWidget()
        
        # 处理概览
        overview_tab = QWidget()
        overview_layout = QVBoxLayout()
        
        # 处理状态图表
        self.status_chart = ChartWidget("📊 处理状态分布")
        overview_layout.addWidget(self.status_chart)
        
        # 文件类型分布
        self.type_chart = ChartWidget("📁 文件类型分布")
        overview_layout.addWidget(self.type_chart)
        
        overview_tab.setLayout(overview_layout)
        tabs.addTab(overview_tab, "📈 处理概览")
        
        # 历史记录表格
        history_tab = QWidget()
        history_layout = QVBoxLayout()
        
        self.history_table = QTableWidget()
        self.history_table.setColumnCount(7)
        self.history_table.setHorizontalHeaderLabels([
            "日期", "文件名", "类型", "状态", "Token", "模型", "耗时"
        ])
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.history_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.history_table.setSelectionBehavior(QTableWidget.SelectRows)
        
        history_layout.addWidget(self.history_table)
        history_tab.setLayout(history_layout)
        tabs.addTab(history_tab, "📋 记录明细")
        
        layout.addWidget(tabs, stretch=1)
        
        self.setLayout(layout)
    
    def _load_data(self):
        """加载统计数据"""
        self._update_stats()
        self._update_charts()
        self._update_history_table()
    
    def _get_time_range(self):
        """获取选择的时间范围"""
        text = self.time_combo.currentText()
        end_date = date.today()
        
        if text == "今日":
            start_date = end_date
        elif text == "本周":
            start_date = end_date - timedelta(days=end_date.weekday())
        elif text == "本月":
            start_date = date(end_date.year, end_date.month, 1)
        else:  # 全部
            start_date = date(2000, 1, 1)
        
        return start_date, end_date
    
    def _get_records_in_range(self, start_date, end_date):
        """获取范围内的历史记录"""
        records = self.history_manager.list_records(limit=1000)
        filtered = []
        
        for r in records:
            if hasattr(r, 'created_at') and r.created_at:
                if isinstance(r.created_at, str):
                    # 处理两种日期格式：'2026-04-21T03:57:02' 和 '2026-04-21 03:57:02'
                    date_str = r.created_at
                    if ' ' in date_str:
                        date_str = date_str.split(' ')[0]
                    elif 'T' in date_str:
                        date_str = date_str.split('T')[0]
                    else:
                        date_str = date_str[:10]  # 只取前10个字符
                    
                    try:
                        r_date = date.fromisoformat(date_str)
                    except Exception:
                        continue  # 如果解析失败，跳过这条记录
                else:
                    r_date = r.created_at.date()
                
                if start_date <= r_date <= end_date:
                    filtered.append(r)
        
        return filtered
    
    def _update_stats(self):
        """更新统计卡片"""
        start_date, end_date = self._get_time_range()
        records = self._get_records_in_range(start_date, end_date)
        
        # 计算统计
        total = len(records)
        success = sum(1 for r in records if r.status == 'completed')
        failed = sum(1 for r in records if r.status == 'failed')
        total_tokens = sum(r.token_usage for r in records)
        
        stats = [
            {
                'title': '总处理',
                'value': total,
                'color': '#2196F3'
            },
            {
                'title': '成功',
                'value': success,
                'color': '#4CAF50'
            },
            {
                'title': '失败',
                'value': failed,
                'color': '#F44336'
            },
            {
                'title': '总Token',
                'value': self._format_token_count(total_tokens),
                'color': '#9C27B0'
            }
        ]
        
        self.stats_grid.set_stats(stats)
    
    def _update_charts(self):
        """更新图表"""
        start_date, end_date = self._get_time_range()
        records = self._get_records_in_range(start_date, end_date)
        
        # 状态统计
        status_count = {
            '成功': 0,
            '失败': 0,
            '跳过': 0
        }
        
        for r in records:
            status = r.status
            if status == 'completed':
                status_count['成功'] += 1
            elif status == 'failed':
                status_count['失败'] += 1
            else:
                status_count['跳过'] += 1
        
        # 绘制状态分布
        self.status_chart.plot_bar(
            list(status_count.keys()),
            list(status_count.values()),
            '状态',
            '数量',
            '处理状态分布'
        )
        
        # 文件类型统计
        type_count = {}
        for r in records:
            ext = r.file_type.upper()
            if ext not in type_count:
                type_count[ext] = 0
            type_count[ext] += 1
        
        sorted_types = sorted(type_count.items(), key=lambda x: x[1], reverse=True)
        types = [t[0] for t in sorted_types[:10]]
        counts = [t[1] for t in sorted_types[:10]]
        
        self.type_chart.plot_bar(
            types, counts, '类型', '数量', '文件类型分布')
    
    def _update_history_table(self):
        """更新历史记录表格"""
        start_date, end_date = self._get_time_range()
        records = self.history_manager.list_records(limit=100)
        
        self.history_table.setRowCount(len(records))
        
        for row, r in enumerate(records):
            # 日期
            date_str = ""
            if hasattr(r, 'created_at') and r.created_at:
                if isinstance(r.created_at, str):
                    date_str = r.created_at[:10]
                else:
                    date_str = r.created_at.strftime('%Y-%m-%d')
            
            self.history_table.setItem(row, 0, QTableWidgetItem(date_str))
            self.history_table.setItem(row, 1, QTableWidgetItem(r.file_name))
            self.history_table.setItem(row, 2, QTableWidgetItem(r.file_type.upper()))
            
            # 状态显示
            status_text = r.status
            if status_text == 'completed':
                status_text = '✅ 成功'
            elif status_text == 'failed':
                status_text = '❌ 失败'
            
            self.history_table.setItem(row, 3, QTableWidgetItem(status_text))
            self.history_table.setItem(row, 4, QTableWidgetItem(str(r.token_usage)))
            
            model_text = f"{r.provider or '-'}/{r.model or '-'}"
            self.history_table.setItem(row, 5, QTableWidgetItem(model_text))
            self.history_table.setItem(row, 6, QTableWidgetItem("-"))
    
    def _format_token_count(self, count):
        """格式化Token数量显示"""
        if count >= 1000000:
            return f"{count / 1000000:.1f}M"
        elif count >= 1000:
            return f"{count / 1000:.1f}K"
        return f"{count}"
