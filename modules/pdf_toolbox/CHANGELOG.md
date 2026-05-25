# PDF工具箱 — 版本记录

## v1.1.0 — 2026-05

- 集成到 Workbench 统一工作台
- PyQt6 → PyQt5 迁移（4 个 GUI 文件，机械转换）
- 去掉独立 QMainWindow，改为 QWidget 嵌入
- 状态栏/进度条方法由 widget 适配器提供

## v1.0.0 — 2026-04

- 初始版本
- PDF 压缩：Screen / Ebook / Printer / Prepress 四档质量
- PDF 合并：手动选择或文件夹批量
- PDF 拆分：自定义页码范围（1-10,20,25-30）
- PyQt6 桌面 GUI
- 内置 Ghostscript 10.07.0
