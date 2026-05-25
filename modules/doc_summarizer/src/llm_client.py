import requests
import time
from typing import Optional, Dict, Any

from logger import get_logger

logger = get_logger("llm")


class LLMClient:
    def __init__(self, base_url: str, api_key: str, model: str, 
                 temperature: float = 0.7, max_tokens: int = 2000,
                 timeout: int = 120, max_retries: int = 2):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.timeout = timeout
        self.max_retries = max_retries
        
        # 根据模型调整超时时间
        if 'max' in model.lower() or '72b' in model or '70b' in model:
            self.timeout = max(timeout, 300)
            logger.info(f"检测到大模型 {model}，超时时间设为 {self.timeout} 秒")
        elif 'plus' in model.lower() or '32b' in model:
            self.timeout = max(timeout, 180)
            logger.info(f"检测到中型模型 {model}，超时时间设为 {self.timeout} 秒")

    def chat(self, prompt: str, system_prompt: Optional[str] = None) -> tuple[str, int]:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens
        }

        logger.info("=" * 60)
        logger.info(f"发送API请求到: {self.base_url}")
        logger.info(f"使用模型: {self.model}")
        logger.info(f"超时时间: {self.timeout} 秒")
        logger.info("=" * 60)

        for attempt in range(self.max_retries):
            try:
                logger.info(f"尝试 {attempt + 1}/{self.max_retries}...")
                
                urls_to_try = [f"{self.base_url}/chat/completions"]
                
                # 如果是通义千问，尝试备用URL
                if "dashscope" in self.base_url:
                    urls_to_try.append("https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions")
                
                for url in urls_to_try:
                    logger.debug(f"请求URL: {url}")
                    try:
                        response = requests.post(
                            url,
                            headers=headers,
                            json=payload,
                            timeout=self.timeout
                        )
                        
                        logger.info(f"响应状态码: {response.status_code}")
                        
                        if response.status_code == 200:
                            result = response.json()
                            assistant_message = result["choices"][0]["message"]["content"]
                            total_tokens = result.get("usage", {}).get("total_tokens", len(prompt) + len(assistant_message))
                            logger.info(f"✅ API调用成功！Token数: {total_tokens}")
                            return assistant_message, total_tokens
                        elif response.status_code == 404 and url != urls_to_try[-1]:
                            logger.warning("⚠️ 404错误，尝试备用URL...")
                            continue
                        else:
                            error_detail = self._get_error_detail(response)
                            logger.error(f"❌ 错误 {response.status_code}: {error_detail}")
                            
                            if attempt < self.max_retries - 1:
                                wait_time = (attempt + 1) * 3
                                logger.info(f"等待 {wait_time} 秒后重试...")
                                time.sleep(wait_time)
                            else:
                                raise Exception(f"API返回错误 {response.status_code}: {error_detail}")
                    except requests.exceptions.RequestException as e:
                        if url != urls_to_try[-1]:
                            logger.warning("⚠️ URL错误，尝试下一个...")
                            continue
                        raise

            except requests.exceptions.Timeout:
                logger.warning("⏱️ 请求超时")
                if attempt < self.max_retries - 1:
                    wait_time = 5
                    logger.info(f"等待 {wait_time} 秒后重试...")
                    time.sleep(wait_time)
                else:
                    suggestion = ""
                    if "max" in self.model.lower():
                        suggestion = "\n💡 提示：qwen-max响应较慢，建议尝试 qwen-plus 或 qwen-turbo，或使用硅基流动"
                    raise Exception(f"请求超时，请检查网络连接{suggestion}")

            except requests.exceptions.ConnectionError:
                logger.error("🔌 连接失败")
                if attempt < self.max_retries - 1:
                    time.sleep(3)
                else:
                    raise Exception("无法连接到API，请检查网络连接或API地址")

            except Exception as e:
                logger.error(f"❌ 异常: {str(e)}", exc_info=True)
                if attempt < self.max_retries - 1:
                    time.sleep(3)
                else:
                    raise Exception(f"API调用失败: {str(e)}")

        return "", 0

    def optimize_prompt(self, original_prompt: str) -> tuple[str, int]:
        """优化提示词"""
        system_prompt = """
你是一个专业的提示词优化专家。请将用户提供的原始提示词优化得更清晰、更有效。

优化原则：
1. 保持核心意图不变
2. 语言简洁明确
3. 结构清晰，使用合适的格式
4. 使提示词更适合LLM理解和执行
5. 不要添加额外内容，只优化现有内容
6. 保持原有的语言（中文输入保持中文，英文输入保持英文）
"""
        
        user_prompt = f"请优化以下提示词：\n\n{original_prompt}"
        
        logger.info("=" * 60)
        logger.info("开始优化提示词...")
        logger.info(f"原始提示词长度: {len(original_prompt)} 字符")
        logger.info("=" * 60)
        
        # 使用较低的温度保持优化结果的稳定性
        original_temperature = self.temperature
        self.temperature = 0.3
        
        try:
            result, tokens = self.chat(user_prompt, system_prompt)
            logger.info(f"✅ 提示词优化完成！消耗Token: {tokens}")
            return result, tokens
        finally:
            # 恢复原始温度设置
            self.temperature = original_temperature

    def _get_error_detail(self, response: requests.Response) -> str:
        try:
            error_data = response.json()
            if 'error' in error_data:
                error_msg = error_data['error']
                if isinstance(error_msg, dict):
                    msg_text = error_msg.get('message', str(error_msg))
                    if 'quota' in msg_text.lower():
                        return "API配额不足，请检查账户余额"
                    elif 'authentication' in msg_text.lower():
                        return "API密钥无效，请检查密钥是否正确"
                    return msg_text
                return str(error_msg)
            return str(error_data)
        except:
            return response.text[:200] if response.text else "无详细信息"
