
"""
Dashboard Widgets - 自定义图表组件
提供基础的图表和统计显示组件
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QGridLayout
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from datetime import datetime, date, timedelta
from pathlib import Path
import sys

# 尝试导入matplotlib，如果没有则提供简化版本
try:
    import matplotlib
    matplotlib.use('Qt5Agg')
    from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.figure import Figure
    import matplotlib.pyplot as plt
    
    # 配置中文字体支持
    def _setup_chinese_font():
        import matplotlib.font_manager as fm
        
        # 尝试查找系统中文字体
        font_paths = [
            'C:/Windows/Fonts/simhei.ttf',      # 黑体
            'C:/Windows/Fonts/msyh.ttc',        # 微软雅黑
            'C:/Windows/Fonts/msyhbd.ttc',      # 微软雅黑粗体
            '/Library/Fonts/SimHei.ttf',         # macOS 黑体
            '/usr/share/fonts/wqy/wqy-microhei.ttc',  # Linux 文泉驿
        ]
        
        found_font = None
        for font_path in font_paths:
            if Path(font_path).exists():
                found_font = font_path
                break
        
        if found_font:
            font_prop = fm.FontProperties(fname=found_font)
            plt.rcParams['font.sans-serif'] = [font_prop.get_name(), 'DejaVu Sans']
            plt.rcParams['font.family'] = 'sans-serif'
            plt.rcParams['axes.unicode_minus'] = False
            matplotlib.rcParams['font.sans-serif'] = [font_prop.get_name(), 'DejaVu Sans']
            matplotlib.rcParams['axes.unicode_minus'] = False
            pass  # Chinese font configured: {found_font}
        else:
            import warnings
            warnings.filterwarnings("ignore", category=UserWarning, message="Glyph.*missing from font")
    
    _setup_chinese_font()
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    print("⚠️  matplotlib not found, using simplified charts")


class ChartWidget(QWidget):
    """
    通用图表组件 - 支持matplotlib图表渲染
    """
    
    def __init__(self, title="图表", parent=None):
        super().__init__(parent)
        self.title = title
        self.fig = None
        self.canvas = None
        self._init_ui()
    
    def _init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        
        # 标题
        title_label = QLabel(self.title)
        title_font = QFont()
        title_font.setPointSize(12)
        title_font.setBold(True)
        title_label.setFont(title_font)
        layout.addWidget(title_label)
        
        # 图表区域
        self.chart_container = QFrame()
        self.chart_container.setStyleSheet("background-color: #f5f5f5; border-radius: 8px;")
        chart_layout = QVBoxLayout()
        self.chart_container.setLayout(chart_layout)
        layout.addWidget(self.chart_container, stretch=1)
        
        self.setLayout(layout)
    
    def clear(self):
        """清空图表"""
        # 清空container中的所有组件
        layout = self.chart_container.layout()
        if layout:
            while layout.count():
                item = layout.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.deleteLater()
        self.canvas = None
        self.fig = None
    
    def plot_trend(self, x_data, y_data, x_label="日期", y_label="值", title="趋势图", 
                  color="#2196F3", y_format=""):
        """
        绘制折线图
        
        Args:
            x_data: X轴数据列表
            y_data: Y轴数据列表
            x_label: X轴标签
            y_label: Y轴标签
            title: 图表标题
            color: 线条颜色
            y_format: Y轴数值格式化字符串
        """
        self.clear()
        
        if not HAS_MATPLOTLIB:
            self._show_simple_chart("图表需要matplotlib库", "请安装matplotlib: pip install matplotlib")
            return
        
        try:
            self.fig = Figure(figsize=(6, 3), dpi=100)
            self.canvas = FigureCanvas(self.fig)
            ax = self.fig.add_subplot(111)
            
            # 绘制折线
            line, = ax.plot(x_data, y_data, color=color, linewidth=2, marker='o', markersize=4)
            ax.set_title(title, fontsize=10)
            ax.set_xlabel(x_label, fontsize=9)
            ax.set_ylabel(y_label, fontsize=9)
            
            # 设置网格
            ax.grid(True, alpha=0.3)
            
            # 格式化Y轴
            if y_format:
                from matplotlib.ticker import FuncFormatter
                ax.yaxis.set_major_formatter(FuncFormatter(lambda x, p: y_format.format(x)))
            
            # 优化布局
            self.fig.tight_layout()
            
            # 添加到界面
            layout = self.chart_container.layout()
            layout.addWidget(self.canvas)
            
        except Exception as e:
            print(f"图表绘制失败: {e}")
            self._show_simple_chart("图表绘制失败", str(e))
    
    def plot_bar(self, categories, values, x_label="类别", y_label="值", title="柱状图", 
                colors=None):
        """
        绘制柱状图
        
        Args:
            categories: 类别名称列表
            values: 对应数值列表
            x_label: X轴标签
            y_label: Y轴标签
            title: 图表标题
            colors: 颜色列表，可选
        """
        self.clear()
        
        if not HAS_MATPLOTLIB:
            self._show_simple_chart("图表需要matplotlib库", "请安装matplotlib: pip install matplotlib")
            return
        
        try:
            self.fig = Figure(figsize=(6, 3), dpi=100)
            self.canvas = FigureCanvas(self.fig)
            ax = self.fig.add_subplot(111)
            
            if colors is None:
                colors = ['#2196F3', '#4CAF50', '#FF9800', '#F44336', '#9C27B0', '#00BCD4']
            
            bars = ax.bar(categories, values, color=colors[:len(categories)])
            
            # 添加数值标签
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{height:.2f}',
                       ha='center', va='bottom', fontsize=8)
            
            ax.set_title(title, fontsize=10)
            ax.set_xlabel(x_label, fontsize=9)
            ax.set_ylabel(y_label, fontsize=9)
            ax.tick_params(axis='x', rotation=45)
            
            self.fig.tight_layout()
            
            layout = self.chart_container.layout()
            layout.addWidget(self.canvas)
            
        except Exception as e:
            print(f"图表绘制失败: {e}")
            self._show_simple_chart("图表绘制失败", str(e))
    
    def _show_simple_chart(self, title, message):
        """显示简化图表（无matplotlib时的备选方案）"""
        self.clear()
        layout = self.chart_container.layout()
        
        title_label = QLabel(title)
        title_label.setStyleSheet("color: #666; font-weight: bold; padding: 10px;")
        message_label = QLabel(message)
        message_label.setStyleSheet("color: #999; padding: 10px;")
        
        v_layout = QVBoxLayout()
        v_layout.addStretch()
        v_layout.addWidget(title_label, 0, Qt.AlignCenter)
        v_layout.addWidget(message_label, 0, Qt.AlignCenter)
        v_layout.addStretch()
        
        container = QWidget()
        container.setLayout(v_layout)
        layout.addWidget(container)


class StatsWidget(QWidget):
    """
    统计数据卡片组件
    显示单个统计数据
    """
    
    def __init__(self, title="统计", value="0", unit="", color="#2196F3", 
                 subtitle="", icon="", parent=None):
        super().__init__(parent)
        self.title = title
        self.value = value
        self.unit = unit
        self.color = color
        self.subtitle = subtitle
        self.icon = icon
        self._init_ui()
    
    def _init_ui(self):
        self.setStyleSheet(f"""
            background-color: {self.color};
            border-radius: 10px;
            color: white;
            padding: 10px;
        """)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(8)
        
        # 标题
        title_label = QLabel(self.title)
        title_label.setStyleSheet("font-size: 14px; font-weight: normal; opacity: 0.9;")
        layout.addWidget(title_label)
        
        # 数值
        value_text = str(self.value)
        if self.unit:
            value_text += f" {self.unit}"
        
        value_label = QLabel(value_text)
        value_label.setStyleSheet("font-size: 28px; font-weight: bold;")
        layout.addWidget(value_label)
        
        # 副标题（可选）
        if self.subtitle:
            subtitle_label = QLabel(self.subtitle)
            subtitle_label.setStyleSheet("font-size: 12px; opacity: 0.8;")
            layout.addWidget(subtitle_label)
        
        layout.addStretch()
        self.setLayout(layout)
    
    def update_value(self, value):
        """更新数值"""
        self.value = value
        # 更新显示
        for i in range(self.layout().count()):
            item = self.layout().itemAt(i)
            widget = item.widget()
            if isinstance(widget, QLabel) and "font-size: 28px" in widget.styleSheet():
                value_text = str(self.value)
                if self.unit:
                    value_text += f" {self.unit}"
                widget.setText(value_text)
                break


class StatsGrid(QWidget):
    """
    统计数据网格组件
    显示多个统计卡片
    """
    
    def __init__(self, stats=None, parent=None):
        super().__init__(parent)
        self.stats_widgets = []
        self._init_ui()
        if stats:
            self.set_stats(stats)
    
    def _init_ui(self):
        self.grid_layout = QGridLayout()
        self.grid_layout.setSpacing(15)
        self.setLayout(self.grid_layout)
    
    def set_stats(self, stats):
        """
        设置统计数据
        
        Args:
            stats: 统计数据列表，每个元素为dict:
                   {
                       'title': '标题',
                       'value': '数值',
                       'unit': '单位',
                       'color': '颜色',
                       'subtitle': '副标题'
                   }
        """
        # 清空现有
        self._clear_stats()
        
        # 添加新的
        for i, stat in enumerate(stats):
            widget = StatsWidget(
                title=stat.get('title', ''),
                value=stat.get('value', 0),
                unit=stat.get('unit', ''),
                color=stat.get('color', '#2196F3'),
                subtitle=stat.get('subtitle', '')
            )
            self.stats_widgets.append(widget)
            
            # 2列布局
            row = i // 2
            col = i % 2
            self.grid_layout.addWidget(widget, row, col)
    
    def _clear_stats(self):
        """清空所有统计卡片"""
        for widget in self.stats_widgets:
            widget.deleteLater()
        self.stats_widgets = []
        
        # 清空布局
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
