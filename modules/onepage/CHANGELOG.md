# 一页通 — 版本记录

## v2.4.0 — 2026-05

- 集成到 Workbench 统一工作台
- MainWindow(QMainWindow) → OnePageContent(QWidget)
- 去除菜单栏（功能按钮已内嵌于界面）
- 去除独立 closeEvent，改为 `stop_batch_processor()` 方法
- 内部导入改为相对导入

## v2.3.0 — 2024-04-29

- 新增输出格式选择（Word / PDF / 两者同时）
- 新增自定义文件名模板（占位符：{template_name}、{index}、{参数列名}）
- 新增 PDF 转换功能（docx2pdf + pywin32 回退）

## v2.2.0 — 2024-04-29

- 新增 Excel 文件绑定与自动同步
- 支持选择工作表
- 文件监听 + 自动同步提示

## v2.1.0 — 2024-04-29

- 新增复制粘贴功能（Ctrl+C/V，右键菜单）
- 粘贴时自动添加新行

## v2.0.0 — 2024-04-28

- 新增内置参数表管理
- 新增 Excel 导入/导出
- 实时数据保存

## v1.0.0 — 2024-04-28

- 初始版本
- Excel 参数读取 + Word 模板占位符替换
- 批量处理
