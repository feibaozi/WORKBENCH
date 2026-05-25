from PyQt5.QtWidgets import QWidget, QVBoxLayout
from .data.config_manager import ConfigManager
from .data.keywords_cache import KeywordsCache
from .ui.theme.theme_manager import ThemeManager
from .engine.executor import ProcessingEngine
from .ui.pages.main_page import MainPage


class SalesToolWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._config = ConfigManager()
        self._theme = ThemeManager(self._config)
        self._keywords_cache = KeywordsCache(self._config)
        self._engine = ProcessingEngine(self._keywords_cache, self._config)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._main_page = MainPage(
            theme_manager=self._theme,
            engine=self._engine,
            config_manager=self._config,
            on_theme_toggle=self._rebuild
        )
        layout.addWidget(self._main_page)

    def _rebuild(self):
        layout = self.layout()
        if layout:
            layout.removeWidget(self._main_page)
            self._main_page.deleteLater()
        self._main_page = MainPage(
            theme_manager=self._theme,
            engine=self._engine,
            config_manager=self._config,
            on_theme_toggle=self._rebuild
        )
        layout.addWidget(self._main_page)
