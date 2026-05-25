import os
from PyQt5.QtWidgets import QApplication, QMainWindow
from PyQt5.QtCore import Qt

from data.config_manager import ConfigManager
from data.keywords_cache import KeywordsCache
from ui.theme.theme_manager import ThemeManager
from engine.executor import ProcessingEngine
from ui.pages.main_page import MainPage


class App:
    APP_NAME = "\u9500\u552e\u6570\u636e\u5904\u7406\u5de5\u5177"
    MIN_WIDTH = 900
    MIN_HEIGHT = 680

    def __init__(self):
        self._qt_app = QApplication.instance()
        if not self._qt_app:
            self._qt_app = QApplication([])

        self._config = ConfigManager()
        self._theme = ThemeManager(self._config)
        self._keywords_cache = KeywordsCache(self._config)
        self._engine = ProcessingEngine(self._keywords_cache, self._config)

        self._window = QMainWindow()
        self._window.setWindowTitle(self.APP_NAME)
        self._window.setMinimumSize(self.MIN_WIDTH, self.MIN_HEIGHT)

        ws = self._config.window_state
        w = ws.get("width", self.MIN_WIDTH)
        h = ws.get("height", self.MIN_HEIGHT)
        x = ws.get("x", -1)
        y = ws.get("y", -1)

        if x >= 0 and y >= 0:
            self._window.setGeometry(x, y, w, h)
        else:
            screen = self._qt_app.primaryScreen()
            if screen:
                screen_geo = screen.availableGeometry()
                x = (screen_geo.width() - w) // 2
                y = (screen_geo.height() - h) // 2
            self._window.setGeometry(x, y, w, h)

        self._build_main_page()
        self._window.closeEvent = self._on_close

    def _build_main_page(self):
        self._main_page = MainPage(
            theme_manager=self._theme,
            engine=self._engine,
            config_manager=self._config,
            on_theme_toggle=self._rebuild
        )
        self._window.setCentralWidget(self._main_page)

    def _rebuild(self):
        self._window.takeCentralWidget()
        self._build_main_page()

    def _on_close(self, event):
        try:
            geo = self._window.geometry()
            self._config.window_state = {
                "width": geo.width(),
                "height": geo.height(),
                "x": geo.x(),
                "y": geo.y()
            }
        except Exception:
            pass
        event.accept()

    def run(self):
        self._window.show()
        self._qt_app.exec()
