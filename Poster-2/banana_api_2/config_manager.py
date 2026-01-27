import os
import json
import logging
from datetime import datetime

# 创建日志记录器
logger = logging.getLogger(__name__)

class ConfigManager:
    """
    配置管理器，用于安全存储和读取配置信息
    """
    
    def __init__(self, config_file='config.json'):
        """
        初始化配置管理器
        
        Args:
            config_file: 配置文件路径
        """
        # Resolve config file path relative to this script's directory if it's a relative path
        if not os.path.isabs(config_file):
            base_dir = os.path.dirname(os.path.abspath(__file__))
            config_file = os.path.join(base_dir, config_file)
            
        self.config_file = config_file
        self.config = self.load_config()
    
    def load_config(self):
        """
        加载配置
        
        Returns:
            dict: 配置字典
        """
        # 首先尝试从配置文件加载
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                logger.info('从配置文件加载配置成功')
                return config
            except Exception as e:
                logger.error(f'从配置文件加载配置失败: {e}')
        
        # 如果配置文件不存在或加载失败，使用默认配置
        default_config = {
            'API_URL': 'https://api.apimart.ai/v1/images/generations',
            'MODEL_CONFIG': {
                'model': 'gemini-3-pro-image-preview',
                'size': '9:16',  # 默认尺寸
                'n': 1,
                'resolution': '4K'  # 默认分辨率
            },
            'API_KEY': ''
        }
        
        logger.info('使用默认配置')
        return default_config
    
    def save_config(self):
        """
        保存配置到文件
        """
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
            logger.info('配置保存成功')
        except Exception as e:
            logger.error(f'配置保存失败: {e}')
    
    def get_api_key(self):
        """
        获取API密钥
        
        优先级：环境变量 > 配置文件 > 默认值
        
        Returns:
            str: API密钥
        """
        # 首先尝试从环境变量获取
        api_key = os.environ.get('APIMART_API_KEY')
        if api_key:
            logger.debug('从环境变量获取API密钥')
            return api_key
        
        # 从配置文件获取
        api_key = self.config.get('API_KEY', '')
        if api_key:
            logger.debug('从配置文件获取API密钥')
            return api_key
        
        # 从原始config.py获取（向后兼容）
        try:
            from config import API_KEY as legacy_api_key
            if legacy_api_key and legacy_api_key != '<token>':
                logger.debug('从config.py获取API密钥')
                # 将密钥保存到配置文件
                self.config['API_KEY'] = legacy_api_key
                self.save_config()
                return legacy_api_key
        except Exception as e:
            logger.debug(f'从config.py获取API密钥失败: {e}')
        
        logger.warning('未找到API密钥')
        return ''
    
    def set_api_key(self, api_key):
        """
        设置API密钥
        
        Args:
            api_key: API密钥
        """
        self.config['API_KEY'] = api_key
        self.save_config()
        logger.info('API密钥已更新')
    
    def get_api_url(self):
        """
        获取API URL
        
        Returns:
            str: API URL
        """
        return self.config.get('API_URL', 'https://api.apimart.ai/v1/images/generations')
    
    def get_model_config(self):
        """
        获取模型配置
        
        Returns:
            dict: 模型配置
        """
        return self.config.get('MODEL_CONFIG', {
            'model': 'gemini-3-pro-image-preview',
            'size': '9:16',
            'n': 1,
            'resolution': '4K'
        })
    
    def validate_api_key(self, api_key):
        """
        验证API密钥
        
        Args:
            api_key: API密钥
        
        Returns:
            bool: 是否有效
        """
        if not api_key:
            logger.warning('API密钥为空')
            return False
        
        if len(api_key) < 20:
            logger.warning('API密钥长度不足')
            return False
        
        logger.debug('API密钥验证通过')
        return True

# 创建全局配置管理器实例
config_manager = ConfigManager()
