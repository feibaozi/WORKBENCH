class ThemeManager:
    THEME_LIGHT = "light"
    THEME_DARK = "dark"

    LIGHT_COLORS = {
        "bg_primary": "#F8FAFC",
        "bg_secondary": "#FFFFFF",
        "bg_tertiary": "#F1F5F9",
        "bg_hover": "#E8F0FE",
        "accent_primary": "#2563EB",
        "accent_primary_hover": "#1D4ED8",
        "accent_success": "#10B981",
        "accent_success_bg": "#D1FAE5",
        "accent_warning": "#F59E0B",
        "accent_warning_bg": "#FEF3C7",
        "accent_danger": "#EF4444",
        "accent_danger_bg": "#FEE2E2",
        "text_primary": "#1E293B",
        "text_secondary": "#64748B",
        "text_tertiary": "#94A3B8",
        "text_inverse": "#FFFFFF",
        "border": "#E2E8F0",
        "border_focus": "#2563EB",
        "progress_bg": "#E2E8F0",
        "scrollbar_bg": "#CBD5E1",
        "scrollbar_fg": "#94A3B8",
    }

    DARK_COLORS = {
        "bg_primary": "#0F0F1A",
        "bg_secondary": "#1A1A2E",
        "bg_tertiary": "#252540",
        "bg_hover": "#2D2D4A",
        "accent_primary": "#7C3AED",
        "accent_primary_hover": "#6D28D9",
        "accent_success": "#34D399",
        "accent_success_bg": "#064E3B",
        "accent_warning": "#FBBF24",
        "accent_warning_bg": "#78350F",
        "accent_danger": "#F87171",
        "accent_danger_bg": "#7F1D1D",
        "text_primary": "#F1F5F9",
        "text_secondary": "#94A3B8",
        "text_tertiary": "#64748B",
        "text_inverse": "#FFFFFF",
        "border": "#334155",
        "border_focus": "#7C3AED",
        "progress_bg": "#334155",
        "scrollbar_bg": "#334155",
        "scrollbar_fg": "#64748B",
    }

    def __init__(self, config_manager):
        self._config = config_manager
        self._current = self._config.theme or self.THEME_LIGHT

    def toggle(self):
        new_theme = self.THEME_DARK if self._current == self.THEME_LIGHT else self.THEME_LIGHT
        self._current = new_theme
        self._config.theme = new_theme

    @property
    def current(self) -> str:
        return self._current

    @property
    def colors(self) -> dict:
        return self.LIGHT_COLORS if self._current == self.THEME_LIGHT else self.DARK_COLORS

    @property
    def is_dark(self) -> bool:
        return self._current == self.THEME_DARK

    @property
    def display_name(self) -> str:
        return "\u660e\u4eae\u6a21\u5f0f" if self._current == self.THEME_LIGHT else "\u6df1\u8272\u6a21\u5f0f"

    def set_theme(self, theme: str):
        if theme in (self.THEME_LIGHT, self.THEME_DARK):
            self._current = theme
            self._config.theme = theme
