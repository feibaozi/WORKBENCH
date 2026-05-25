# 图片转PDF — 版本记录

## v1.1.0 — 2026-05

- 集成到 Workbench 统一工作台
- 拆分为 `converter.py`（核心线程 + 列表组件）和 `widget.py`（UI 适配器）
- 去掉独立 QMainWindow，改为 QWidget 嵌入

## v1.0.0

- 初始版本
- 支持 JPG/PNG/BMP/GIF/TIFF/WebP
- 拖放添加图片
- 页面大小（A4/Letter/Legal）、方向、边距、缩放模式设置
- 批量转换 + 进度显示
- PyQt5 桌面 GUI
