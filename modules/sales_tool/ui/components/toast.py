from PyQt5.QtWidgets import QFrame, QLabel, QVBoxLayout, QApplication
from PyQt5.QtCore import QTimer, Qt, QPropertyAnimation, QPoint
from PyQt5.QtGui import QColor


class Toast(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide_toast)
        self._label = QLabel(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 10, 18, 10)
        layout.addWidget(self._label)
        self.setFixedHeight(44)
        self.hide()

    def show_message(self, message: str, duration_ms: int = 2500,
                     bg_color: str = "#333333"):
        self._timer.stop()
        self._label.setText(message)
        self._label.setStyleSheet(f"color: white; font-size: 14px;")
        self.setStyleSheet(
            f"background-color: {bg_color}; border-radius: 16px;"
        )
        self.adjustSize()
        self.show()
        self.raise_()
        if self.parent():
            pw = self.parent().width()
            self.move((pw - self.width()) // 2, self.parent().height() - 70)
        self._timer.start(duration_ms)

    def hide_toast(self):
        self.hide()
