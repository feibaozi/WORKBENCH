import json
from pathlib import Path
from typing import Dict, Any, Optional, List

try:
    import keyring
    HAS_KEYRING = True
except ImportError:
    HAS_KEYRING = False


# API供应商配置
API_PROVIDERS = {
    "silicon": {
        "name": "✨ 硅基流动（推荐）",
        "base_url": "https://api.siliconflow.cn/v1",
        "models": [
            "Qwen/Qwen3.6-Plus",
            "Qwen/Qwen3.6-Turbo",
            "Qwen/Qwen2.5-Plus",
            "Qwen/Qwen2.5-Turbo",
            "meta-llama/Llama-3-70B-Instruct",
            "deepseek-ai/DeepSeek-V3"
        ],
        "notes": "稳定可靠，支持多种模型，价格实惠\n官网: https://siliconflow.cn"
    },
    "deepseek": {
        "name": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "models": [
            "deepseek-chat",
            "deepseek-coder"
        ],
        "notes": "官网: https://platform.deepseek.com"
    },
    "openai": {
        "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "models": [
            "gpt-4-turbo",
            "gpt-4",
            "gpt-3.5-turbo"
        ],
        "notes": "需要科学上网"
    },
    "tongyi": {
        "name": "通义千问",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "alt_base_url": "https://dashscope.aliyuncs.com/api/v1",
        "models": [
            "qwen-turbo",
            "qwen-plus",
            "qwen-max",
            "qwen-coder-plus",
            "qwen-long",
            "qwen3.6-turbo",
            "qwen3.6-plus",
            "qwen2.5-turbo",
            "qwen2.5-plus",
            "qwen2.5-coder-32b-instruct",
            "qwen2.5-72b-instruct"
        ],
        "notes": "阿里云API\n💡 提示：qwen-max响应较慢，推荐用qwen-plus或qwen-turbo\n如遇问题请尝试硅基流动"
    }
}


DEFAULT_CONFIG = {
    "version": "1.0",
    "general": {
        "default_output_dir": "desktop",
        "output_encoding": "utf-8-sig",
        "output_format": "txt",
        "auto_open_output": True,
        "skip_existing": True
    },
    "file_types": {
        "enabled": ["pptx", "ppt", "docx", "doc", "pdf", "txt", "md"],
        "max_file_size_mb": 50
    },
    "api": {
        "provider": "silicon",
        "silicon": {
            "base_url": "https://api.siliconflow.cn/v1",
            "api_key": "",
            "model": "Qwen/Qwen3.6-Plus",
            "temperature": 0.7,
            "max_tokens": 2000,
            "timeout": 120,
            "max_retries": 2
        },
        "tongyi": {
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "api_key": "",
            "model": "qwen-plus",
            "temperature": 0.7,
            "max_tokens": 2000,
            "timeout": 180,
            "max_retries": 2
        },
        "deepseek": {
            "base_url": "https://api.deepseek.com/v1",
            "api_key": "",
            "model": "deepseek-chat",
            "temperature": 0.7,
            "max_tokens": 2000,
            "timeout": 120,
            "max_retries": 2
        },
        "openai": {
            "base_url": "https://api.openai.com/v1",
            "api_key": "",
            "model": "gpt-4-turbo",
            "temperature": 0.7,
            "max_tokens": 2000,
            "timeout": 120,
            "max_retries": 2
        }
    },
    "prompt": {
        "use_custom": False,
        "default_template": "course_summary",
        "default_by_type": {
            "pptx": "请总结以下文档的核心内容，分点列出关键信息，控制在500字以内。",
            "docx": "请总结以下文档的核心内容，分点列出关键信息，控制在500字以内。",
            "pdf": "请总结以下文档的核心内容，分点列出关键信息，控制在500字以内。",
            "txt": "请总结以下文本的核心内容，分点列出关键信息。"
        },
        "style": "standard",
        "length": "medium",
        "language_style": "casual"
    },
    "cache": {
        "enabled": True,
        "max_memory_size": 100,
        "max_disk_size_mb": 1024,
        "ttl_days": 7
    },
    "concurrency": {
        "max_workers": 4,
        "qps_limit": 2.0
    },
    "cost": {
        "daily_budget": 10.0,
        "monthly_budget": 100.0,
        "warning_threshold": 80.0,
        "pause_on_over": True,
        "enabled": True
    },
    "history": {
        "retention_days": 90,
        "auto_save": True,
        "enabled": True
    }
}


class ConfigManager:
    def __init__(self, config_path: Path = None):
        if config_path is None:
            config_path = Path.home() / ".doc_summarizer" / "config.json"
        self.config_path = config_path
        self._config: Dict[str, Any] = {}
        self._load()

    def _load(self):
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    loaded_config = json.load(f)
                    self._config = self._merge_config(DEFAULT_CONFIG.copy(), loaded_config)
                    self._save()
            except Exception as e:
                print(f"加载配置出错: {e}")
                self._config = DEFAULT_CONFIG.copy()
                self._save()
        else:
            self._config = DEFAULT_CONFIG.copy()
            self._save()

    def _merge_config(self, default: Dict, loaded: Dict) -> Dict:
        for key, value in default.items():
            if key in loaded:
                if isinstance(value, dict) and isinstance(loaded[key], dict):
                    loaded[key] = self._merge_config(value, loaded[key])
            else:
                loaded[key] = value
        return loaded

    def _save(self):
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self._config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存配置失败: {e}")

    def get(self, key_path: str, default: Any = None) -> Any:
        keys = key_path.split('.')
        value = self._config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value

    def set(self, key_path: str, value: Any):
        keys = key_path.split('.')
        config = self._config
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        config[keys[-1]] = value
        self._save()

    def get_api_key(self, provider: str = None) -> Optional[str]:
        if not provider:
            provider = self.get("api.provider", "silicon")
        
        if HAS_KEYRING:
            try:
                key = keyring.get_password("doc_summarizer", f"{provider}_api_key")
                if key and key.strip():
                    return key.strip()
            except:
                pass
        
        key = self.get(f"api.{provider}.api_key", "")
        if key and key.strip():
            return key.strip()
        
        return None

    def set_api_key(self, api_key: str, provider: str = None):
        if not provider:
            provider = self.get("api.provider", "silicon")
        
        cleaned_key = api_key.strip() if api_key else ""
        
        if HAS_KEYRING:
            try:
                keyring.set_password("doc_summarizer", f"{provider}_api_key", cleaned_key)
            except:
                pass
        
        self.set(f"api.{provider}.api_key", cleaned_key)

    def get_provider_info(self, provider: str) -> Optional[Dict[str, Any]]:
        return API_PROVIDERS.get(provider)

    def get_all_providers(self) -> List[str]:
        return list(API_PROVIDERS.keys())

    def get_provider_models(self, provider: str) -> List[str]:
        provider_info = self.get_provider_info(provider)
        if provider_info:
            return provider_info.get("models", [])
        return []

    def get_provider_base_url(self, provider: str) -> Optional[str]:
        provider_info = self.get_provider_info(provider)
        if provider_info:
            return provider_info.get("base_url")
        return None

    @property
    def config(self) -> Dict[str, Any]:
        return self._config.copy()
