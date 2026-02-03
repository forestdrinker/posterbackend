import os
import json
import logging
from app.config import settings

logger = logging.getLogger(__name__)

class ConfigManager:
    """
    配置管理器，用于安全存储和读取配置信�?
    """
    
    def __init__(self, config_file='config.json'):
        self.config_file = config_file
        self.config = self.load_config()
    
    def load_config(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f'加载配置失败: {e}')
        
        return {
            'API_URL': 'https://api.apimart.ai/v1/images/generations',
            'MODEL_CONFIG': {
                'model': 'gemini-3-pro-image-preview',
                'size': '9:16',
                'n': 1,
                'resolution': '4K'
            },
            'API_KEY': settings.BANANA_API_KEY
        }
    
    def save_config(self):
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f'保存配置失败: {e}')
    
    def get_api_key(self):
        return self.config.get('API_KEY', settings.BANANA_API_KEY)
    
    def set_api_key(self, api_key):
        self.config['API_KEY'] = api_key
        self.save_config()

config_manager = ConfigManager()
