# 文档智能总结系统 — 版本记录

## v1.1.0 — 2026-05

- 集成到 Workbench 统一工作台
- MainWindow(QMainWindow) → DocSummarizerContent(QWidget)
- closeEvent 逻辑改为 `cleanup()` 方法（由 widget 适配器调用）
- 修复 Windows 控制台输出编码问题（emoji print → pass）

## v1.0.0

- 初始版本
- 多格式支持：PPTX/PPT、DOCX/DOC、PDF、TXT、MD
- 大模型 API 集成（OpenAI、通义千问、DeepSeek 等）
- 并发处理 + 令牌桶限速
- 两级缓存（内存 LRU + 文件缓存）
- 提示词模板系统（6 个内置 + 自定义）
- 提示词优化器
- 成本追踪 + 预算管理
- 处理历史（SQLite）
- 外观系统（6 个主题）
- 仪表板（matplotlib 图表）
- PyQt5 桌面 GUI
