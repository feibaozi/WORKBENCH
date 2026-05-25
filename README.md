# Workbench — 工具工作台

将多个独立 GUI 工具集成到统一界面的 PyQt5 应用。侧边栏导航，一键切换工具，状态保持不丢失。

## 工具列表

| 工具 | 描述 |
|------|------|
| 图片转PDF | 拖放图片 → 设置页面参数 → 生成 PDF |
| PDF工具箱 | PDF 压缩（4级质量）、合并、拆分（自定义页码） |
| 一页通 | 金融产品文档自动化：参数表 + Word 模板占位符替换 + 批量输出 Word/PDF |
| 文档智能总结 | 批量处理 PPT/Word/PDF，调用 LLM API 生成摘要，支持多格式输出 |
| 销售数据处理 | 日度打款 / 周度认申赎数据处理，关键字筛选，自动生成 Excel 报表 |

## 快速开始

```bash
cd WORKBENCH
pip install -r requirements.txt
python main.py
```

双击 `run_workbench.bat` 也可以在 Windows 上直接启动。

### 从 Calendar-Widget 启动

Calendar-Widget 的 TitleBar 中有 **Workbench** 按钮，点击即可弹出工作台窗口。需先构建 calendar-widget：
```bash
cd VScode/calendar-widget
npm run build
```

## 目录结构

```
WORKBENCH/
├── main.py                     # 统一入口，注册所有工具
├── requirements.txt            # 全局依赖
├── run_workbench.bat           # Windows 双击启动
├── README.md
│
├── workbench/                  # 工作台框架
│   ├── main_window.py          # 侧边栏 + QStackedWidget 主窗口
│   └── styles.py               # 全局 QSS 样式
│
└── modules/                    # 工具模块
    ├── image_to_pdf/           # 图片转PDF
    │   ├── widget.py           # 适配器（QWidget）
    │   └── converter.py        # 转换线程 + 图片列表组件
    │
    ├── pdf_toolbox/            # PDF工具箱
    │   ├── widget.py
    │   ├── core/               # 压缩/合并/拆分核心逻辑
    │   ├── gui/                # 三个标签页 UI
    │   └── gs10.07.0/          # Ghostscript 引擎
    │
    ├── onepage/                # 一页通
    │   ├── widget.py
    │   ├── core/               # 数据管理、Word/PDF 处理
    │   ├── ui/                 # 主界面 + 对话框
    │   └── config/             # 配置文件
    │
    ├── doc_summarizer/         # 文档智能总结
    │   ├── widget.py
    │   └── src/                # 全文处理引擎 + GUI
    │
    └── sales_tool/             # 销售数据处理
        ├── widget.py
        ├── data/               # 配置 + 关键字缓存
        ├── engine/             # 日度/周度处理策略
        └── ui/                 # 拖放组件 + 进度/结果面板
```

## 扩展新工具

1. 在 `WORKBENCH_dev/` 中独立开发，用 PyQt5 + `QWidget` 作为顶层
2. 完成后复制到 `modules/<tool_name>/`
3. 创建 `widget.py`，导出 `QWidget` 子类
4. 在 `main.py` 中添加注册：`window.register_tool("id", MyWidget(), "显示名称")`

约束：使用 PyQt5，不创建自己的 QApplication，不创建 QMainWindow，耗时操作用 QThread。

## 技术栈

- **GUI**：PyQt5
- **文档处理**：python-docx、openpyxl、python-pptx、pdfplumber、PyPDF2
- **LLM 调用**：openai、requests
- **PDF 压缩**：Ghostscript 10.07.0（内置于 pdf_toolbox）
- **数据处理**：pandas
- **日历组件**（独立运行）：Electron + React + TypeScript + Tailwind CSS

## 版本历史

### v1.0.0 — 2026-05

- 初始集成版本
- 5 个工具合并到统一工作台
- pdf_toolbox 从 PyQt6 迁移至 PyQt5
- sales_tool 从 PySide6 迁移至 PyQt5
- calendar-widget 添加 Workbench 启动按钮
- 统一依赖管理、统一侧边栏导航
