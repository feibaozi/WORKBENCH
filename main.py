import sys
import os

WORKBENCH_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, WORKBENCH_DIR)

from PyQt5.QtWidgets import QApplication
from workbench.main_window import WorkbenchWindow
from modules.image_to_pdf.widget import ImageToPdfWidget
from modules.pdf_toolbox.widget import PdfToolboxWidget
from modules.onepage.widget import OnePageWidget

# doc_summarizer needs its src/ on sys.path for absolute imports
sys.path.insert(0, os.path.join(WORKBENCH_DIR, 'modules', 'doc_summarizer', 'src'))
from modules.doc_summarizer.widget import DocSummarizerWidget

# sales_tool uses relative imports — no extra sys.path needed
from modules.sales_tool.widget import SalesToolWidget


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Workbench")
    app.setStyle("Fusion")

    window = WorkbenchWindow()
    window.register_tool("image_to_pdf", ImageToPdfWidget(), "图片转PDF")
    window.register_tool("pdf_toolbox", PdfToolboxWidget(), "PDF工具箱")
    window.register_tool("onepage", OnePageWidget(), "一页通")
    window.register_tool("doc_summarizer", DocSummarizerWidget(), "文档智能总结")
    window.register_tool("sales_tool", SalesToolWidget(), "销售数据处理")
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
