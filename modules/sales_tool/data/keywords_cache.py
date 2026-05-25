import os
import pandas as pd
import pickle
from datetime import datetime
from ..utils.file_hash import compute_file_hash
from ..utils.path_utils import get_app_data_dir, ensure_dir


class KeywordsCache:
    def __init__(self, config_manager):
        self._config = config_manager
        self._cache_dir = os.path.join(get_app_data_dir(), ".cache")
        ensure_dir(self._cache_dir)

    def load_keywords(self, keywords_path: str) -> list:
        if not keywords_path or not os.path.exists(keywords_path):
            return []

        current_hash = compute_file_hash(keywords_path)
        cache_data = self._config.keywords_cache

        if cache_data.get("path_hash") == current_hash and cache_data.get("keywords"):
            return cache_data["keywords"]

        try:
            keywords_df = pd.read_excel(keywords_path)
            keywords = keywords_df.iloc[:, 0].dropna().tolist()
            keywords = [str(kw) for kw in keywords]
        except Exception:
            keywords = []

        self._config.keywords_cache = {
            "path_hash": current_hash,
            "keywords": keywords,
            "last_updated": datetime.now().isoformat()
        }
        return keywords

    def clear_cache(self):
        self._config.keywords_cache = {
            "path_hash": "",
            "keywords": [],
            "last_updated": ""
        }
