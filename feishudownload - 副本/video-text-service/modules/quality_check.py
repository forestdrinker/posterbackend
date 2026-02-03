"""
质检 API 客户端
"""
import requests
from utils.logger import logger
from config import config


class QualityCheckClient:
    def __init__(self):
        self.api_url = config.QUALITY_CHECK_API_URL
        self.api_key = config.QUALITY_CHECK_API_KEY
    
    def check(self, text: str) -> str:
        """
        调用质检 API
        
        Args:
            text: 待检查的文案
            
        Returns:
            检查结果: "pass" | "block" | "review"
        """
        try:
            logger.info(f"开始质检，文本长度: {len(text)}")
            
            if not self.api_url:
                raise ValueError("未配置 QUALITY_CHECK_API_URL，请联系宇德获取")
            
            headers = {
                'Content-Type': 'application/json'
            }
            
            if self.api_key:
                headers['Authorization'] = f'Bearer {self.api_key}'
            
            # 请求格式（根据实际 API 调整）
            payload = {
                "text": text
            }
            
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            
            # 解析结果（根据实际格式调整）
            if 'result' in result:
                check_result = result['result']
            elif 'status' in result:
                check_result = result['status']
            else:
                raise ValueError(f"无法解析质检返回: {result}")
            
            # 标准化结果
            check_result = check_result.lower()
            if check_result not in ['pass', 'block', 'review']:
                logger.warning(f"未知的质检结果: {check_result}，默认为 review")
                check_result = 'review'
            
            logger.info(f"质检结果: {check_result}")
            return check_result
            
        except Exception as e:
            logger.error(f"质检失败: {str(e)}")
            # 质检失败时，默认需要人工审核
            return "review"


# 单例
quality_check_client = QualityCheckClient()
