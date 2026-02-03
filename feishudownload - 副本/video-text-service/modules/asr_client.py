"""
阿里百炼 ASR 客户端
"""
import json
import requests
from utils.logger import logger
from config import config


class AliyunASRClient:
    def __init__(self):
        self.api_key = config.ALIYUN_API_KEY
        self.model = config.ALIYUN_ASR_MODEL
        self.url = config.ALIYUN_ASR_URL
    
    def transcribe(self, audio_url: str, format: str = "mp3") -> str:
        """
        调用阿里百炼 Paraformer-v2 进行语音识别
        
        Args:
            audio_url: 音频文件的公网 URL
            format: 音频格式 (mp3, mp4, wav, etc.)
            
        Returns:
            识别出的文本
        """
        try:
            logger.info(f"开始 ASR 识别: {audio_url} (Format: {format})")
            
            headers = {
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json'
            }
            
            payload = {
                "model": self.model,
                "input": {
                    "file_urls": [audio_url]
                },
                "parameters": {
                    "format": format
                }
            }
            
            response = requests.post(
                self.url,
                headers=headers,
                json=payload,
                timeout=120
            )
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"ASR 返回: {json.dumps(result, ensure_ascii=False)}")
            
            # 解析结果（根据实际 API 返回格式调整）
            if 'output' in result:
                output = result['output']
                if 'results' in output and len(output['results']) > 0:
                    text = output['results'][0].get('transcription', {}).get('text', '')
                elif 'text' in output:
                    text = output['text']
                else:
                    text = ''
            else:
                text = ''
            
            if not text:
                logger.warning("ASR 未识别出文本")
                raise ValueError("ASR 识别结果为空")
            
            logger.info(f"ASR 识别成功: {text[:100]}...")
            return text
            
        except Exception as e:
            logger.error(f"ASR 识别失败: {str(e)}")
            raise


# 单例
asr_client = AliyunASRClient()
