"""
文件上传模块：上传 mp3 到静态服务器
"""
import requests
from pathlib import Path
from utils.logger import logger
from config import config


class FileUploader:
    def __init__(self):
        self.upload_url = config.STATIC_UPLOAD_URL
        self.api_key = config.STATIC_UPLOAD_KEY
        self.base_url = config.STATIC_BASE_URL
    
    def upload(self, file_path: str) -> str:
        """
        上传文件到静态服务器
        
        Args:
            file_path: 本地文件路径
            
        Returns:
            文件的公网访问 URL
        """
        try:
            logger.info(f"开始上传文件: {file_path}")
            
            if not self.upload_url:
                raise ValueError("未配置 STATIC_UPLOAD_URL，请联系宇德获取")
            
            file_name = Path(file_path).name
            
            with open(file_path, 'rb') as f:
                files = {'file': (file_name, f, 'audio/mpeg')}
                
                headers = {}
                if self.api_key:
                    headers['Authorization'] = f'Bearer {self.api_key}'
                
                response = requests.post(
                    self.upload_url,
                    files=files,
                    headers=headers,
                    timeout=60
                )
                response.raise_for_status()
                
                # 根据实际返回格式解析
                # 示例：{"url": "https://static.example.com/audio/xxx.mp3"}
                result = response.json()
                
                if 'url' in result:
                    file_url = result['url']
                elif 'data' in result and 'url' in result['data']:
                    file_url = result['data']['url']
                else:
                    # 如果返回格式不同，需要调整
                    file_url = f"{self.base_url}/{file_name}"
                
                logger.info(f"文件上传成功: {file_url}")
                return file_url
                
        except Exception as e:
            logger.error(f"上传文件失败: {str(e)}")
            raise


# 单例
uploader = FileUploader()
