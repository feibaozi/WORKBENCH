
from dataclasses import dataclass
from typing import Dict, Optional
from pathlib import Path
import json


# 模型价格配置 - 单位：元/1K tokens
MODEL_PRICING = {
    "silicon": {
        "Qwen/Qwen3.6-Turbo": {"input": 0.001, "output": 0.001},
        "Qwen/Qwen3.6-Plus": {"input": 0.003, "output": 0.003},
        "Qwen/Qwen2.5-Coder-32B-Instruct": {"input": 0.002, "output": 0.002},
        "deepseek-ai/DeepSeek-V3": {"input": 0.0015, "output": 0.0015}
    },
    "openai": {
        "gpt-3.5-turbo": {"input": 0.01, "output": 0.015},
        "gpt-4": {"input": 0.03, "output": 0.06},
        "gpt-4o": {"input": 0.02, "output": 0.04}
    },
    "ollama": {
        "llama3.1": {"input": 0.0, "output": 0.0},
        "qwen2.5": {"input": 0.0, "output": 0.0}
    }
}


@dataclass
class CostEstimate:
    input_tokens: int
    output_tokens: int
    input_cost: float
    output_cost: float
    total_cost: float
    model: str
    provider: str


class CostCalculator:
    """成本计算器"""
    
    def __init__(self, config_dir: Optional[Path] = None):
        if config_dir is None:
            config_dir = Path.home() / ".doc_summarizer"
        self.config_dir = config_dir
        self.pricing = MODEL_PRICING.copy()
        self._load_custom_pricing()
    
    def _load_custom_pricing(self):
        """加载自定义价格配置"""
        pricing_file = self.config_dir / "model_pricing.json"
        if pricing_file.exists():
            try:
                with open(pricing_file, "r", encoding="utf-8") as f:
                    custom_pricing = json.load(f)
                    # 合并自定义价格
                    for provider, models in custom_pricing.items():
                        if provider not in self.pricing:
                            self.pricing[provider] = {}
                        self.pricing[provider].update(models)
            except Exception as e:
                print(f"Failed to load custom pricing: {e}")
    
    def calculate_cost(
        self,
        provider: str,
        model: str,
        input_tokens: int,
        output_tokens: int
    ) -> CostEstimate:
        """计算调用成本"""
        provider_pricing = self.pricing.get(provider, {})
        model_pricing = provider_pricing.get(model, {"input": 0.001, "output": 0.001})
        
        input_cost = (input_tokens / 1000) * model_pricing["input"]
        output_cost = (output_tokens / 1000) * model_pricing["output"]
        total_cost = input_cost + output_cost
        
        return CostEstimate(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            input_cost=input_cost,
            output_cost=output_cost,
            total_cost=total_cost,
            model=model,
            provider=provider
        )
    
    def estimate_for_content(
        self,
        provider: str,
        model: str,
        content_length: int,
        output_ratio: float = 0.3  # 预估输出为输入的30%
    ) -> CostEstimate:
        """根据内容长度预估成本"""
        # 简单估算：1汉字≈2 tokens，1英文词≈1.3 tokens
        # 这里使用简化估算：content_length × 1.5
        estimated_input_tokens = int(content_length * 1.5)
        estimated_output_tokens = int(estimated_input_tokens * output_ratio)
        
        return self.calculate_cost(
            provider=provider,
            model=model,
            input_tokens=estimated_input_tokens,
            output_tokens=estimated_output_tokens
        )
    
    def get_model_price(self, provider: str, model: str) -> Dict[str, float]:
        """获取模型价格"""
        provider_pricing = self.pricing.get(provider, {})
        return provider_pricing.get(model, {"input": 0.001, "output": 0.001})
    
    def list_models(self, provider: str) -> Dict[str, Dict[str, float]]:
        """列出供应商的所有模型价格"""
        return self.pricing.get(provider, {}).copy()
    
    def recommend_model(
        self,
        provider: str,
        priority: str = "balanced"  # "cheap", "balanced", "quality"
    ) -> Optional[str]:
        """推荐模型"""
        models = self.list_models(provider)
        if not models:
            return None
        
        if priority == "cheap":
            # 选最便宜的
            return min(models.keys(), key=lambda m: models[m]["input"])
        elif priority == "quality":
            # 选名字包含 Plus、Pro、Turbo、4o 的
            quality_keywords = ["plus", "pro", "4o", "v3", "32b"]
            for model in models:
                if any(k in model.lower() for k in quality_keywords):
                    return model
            return list(models.keys())[0]
        else:  # balanced
            return list(models.keys())[0] if models else None
