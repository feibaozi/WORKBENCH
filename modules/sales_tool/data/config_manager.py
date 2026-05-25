import json
import os
from ..utils.path_utils import get_app_data_dir, ensure_dir

DEFAULT_CONFIG = {
    "theme": "light",
    "last_mode": "daily",
    "output_dir": "",
    "keywords_path": "",
    "keywords_cache": {
        "path_hash": "",
        "keywords": [],
        "last_updated": ""
    },
    "window_state": {
        "width": 960,
        "height": 740,
        "x": -1,
        "y": -1
    },
    "recent_files": [],
    "custom_exclude_keywords": ["基金", "收益凭证"]
}


class ConfigManager:
    def __init__(self):
        self._config_dir = get_app_data_dir()
        self._config_path = os.path.join(self._config_dir, "config.json")
        self._data = {}
        self._load()

    def _load(self):
        if os.path.exists(self._config_path):
            try:
                with open(self._config_path, "r", encoding="utf-8") as f:
                    self._data = json.load(f)
            except (json.JSONDecodeError, OSError):
                self._data = {}
        for key, value in DEFAULT_CONFIG.items():
            if key not in self._data:
                self._data[key] = value
        self._save()

    def _save(self):
        ensure_dir(self._config_dir)
        with open(self._config_path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        self._data[key] = value
        self._save()

    def update(self, updates: dict):
        self._data.update(updates)
        self._save()

    @property
    def theme(self):
        return self.get("theme", "light")

    @theme.setter
    def theme(self, value):
        self.set("theme", value)

    @property
    def last_mode(self):
        return self.get("last_mode", "daily")

    @last_mode.setter
    def last_mode(self, value):
        self.set("last_mode", value)

    @property
    def output_dir(self):
        return self.get("output_dir", "")

    @output_dir.setter
    def output_dir(self, value):
        self.set("output_dir", value)

    @property
    def keywords_path(self):
        return self.get("keywords_path", "")

    @keywords_path.setter
    def keywords_path(self, value):
        self.set("keywords_path", value)

    @property
    def keywords_cache(self):
        return self.get("keywords_cache", {})

    @keywords_cache.setter
    def keywords_cache(self, value):
        self.set("keywords_cache", value)

    @property
    def window_state(self):
        return self.get("window_state", DEFAULT_CONFIG["window_state"])

    @window_state.setter
    def window_state(self, value):
        self.set("window_state", value)

    @property
    def recent_files(self):
        return self.get("recent_files", [])

    @property
    def custom_exclude_keywords(self):
        return self.get("custom_exclude_keywords", [])

    def add_recent_file(self, file_path: str, mode: str):
        recent = self.recent_files
        entry = {"path": file_path, "mode": mode}
        recent = [e for e in recent if e.get("path") != file_path]
        recent.insert(0, entry)
        if len(recent) > 10:
            recent = recent[:10]
        self.set("recent_files", recent)
