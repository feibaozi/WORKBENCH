SIDEBAR_STYLE = """
QWidget#sidebar {
    background-color: #2c3e50;
    min-width: 200px;
}
QPushButton.tool-btn {
    text-align: left;
    padding: 14px 20px;
    border: none;
    border-radius: 0px;
    color: #bdc3c7;
    font-size: 14px;
    background-color: transparent;
}
QPushButton.tool-btn:hover {
    background-color: #34495e;
    color: #ecf0f1;
}
QPushButton.tool-btn:checked {
    background-color: #3498db;
    color: #ffffff;
    font-weight: bold;
}
QLabel#sidebar-title {
    color: #ecf0f1;
    font-size: 18px;
    font-weight: bold;
    padding: 20px 20px 10px 20px;
}
"""

SHARED_STYLE = """
QMainWindow {
    background-color: #f5f6fa;
}
QSplitter::handle {
    background-color: #dcdde1;
    width: 1px;
}
QStatusBar {
    background-color: #ecf0f1;
    color: #7f8c8d;
    font-size: 12px;
    border-top: 1px solid #dcdde1;
}
"""
