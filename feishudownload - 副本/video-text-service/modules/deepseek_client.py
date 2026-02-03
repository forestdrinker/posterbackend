"""
DeepSeek 文案仿写客户端
"""
import requests
from utils.logger import logger
from config import config


class DeepSeekClient:
    def __init__(self):
        self.api_url = config.DEEPSEEK_API_URL
        self.api_key = config.DEEPSEEK_API_KEY
        self.model = config.DEEPSEEK_MODEL
        self.temperature = config.DEEPSEEK_TEMPERATURE
    
    def rewrite(self, original_text: str) -> str:
        """
        调用 DeepSeek API 进行文案仿写
        
        Args:
            original_text: 原始文案
            
        Returns:
            仿写后的文案
        """
        try:
            logger.info(f"开始文案仿写，原文长度: {len(original_text)}")
            
            if not self.api_url:
                raise ValueError("未配置 DEEPSEEK_API_URL，请联系胡超获取")
            
            # 构建 prompt
            prompt = config.REWRITE_PROMPT_TEMPLATE.format(
                original_text=original_text
            )
            
            headers = {
                'Content-Type': 'application/json'
            }
            
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'
            
            # 标准 OpenAI 格式（假设兼容）
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "temperature": self.temperature,
                "max_tokens": 500
            }
            
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            
            result = response.json()
            
            # 解析结果（根据实际 API 格式调整）
            if 'choices' in result and len(result['choices']) > 0:
                rewritten_text = result['choices'][0]['message']['content'].strip()
            elif 'result' in result:
                rewritten_text = result['result'].strip()
            else:
                raise ValueError(f"无法解析 DeepSeek 返回: {result}")
            
            logger.info(f"文案仿写成功: {rewritten_text[:100]}...")
            return rewritten_text
            
        except Exception as e:
            logger.error(f"文案仿写失败: {str(e)}")
            raise


# 单例
deepseek_client = DeepSeekClient()
