"""
工具模块：日志、路径管理、配置加载等通用功能
"""
import os
import sys
import logging
from pathlib import Path
from functools import wraps
from dotenv import load_dotenv


# ========== 路径管理 ==========
def get_project_root():
    """获取项目根目录"""
    current_file = Path(__file__).resolve()
    return current_file.parent.parent


def ensure_dir(path):
    """确保目录存在，不存在则创建"""
    Path(path).mkdir(parents=True, exist_ok=True)
    return path


def get_abs_path(relative_path):
    """将相对路径转为绝对路径（相对于项目根目录）"""
    root = get_project_root()
    return root / relative_path


# ========== 配置加载 ==========
class Config:
    """配置管理类"""
    
    _instance = None
    _loaded = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._loaded:
            self._load_config()
            self._loaded = True
    
    def _load_config(self):
        """加载配置文件"""
        config_path = get_project_root() / 'config.env'
        if not config_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {config_path}")
        
        load_dotenv(config_path)
        
        # 问卷星配置
        self.WJX_USERNAME = os.getenv('WJX_USERNAME')
        self.WJX_PASSWORD = os.getenv('WJX_PASSWORD')
        self.WJX_SURVEY_ID = os.getenv('WJX_SURVEY_ID')
        
        # 路径配置
        self.DOWNLOAD_DIR = get_abs_path(os.getenv('DOWNLOAD_DIR', 'data/00_downloads'))
        self.EXTRACTED_DIR = get_abs_path(os.getenv('EXTRACTED_DIR', 'data/01_extracted'))
        self.MP3_DIR = get_abs_path(os.getenv('MP3_DIR', 'data/02_mp3'))
        self.AUDIT_DIR = get_abs_path(os.getenv('AUDIT_DIR', 'data/03_audit'))
        self.ARCHIVE_PASS_DIR = get_abs_path(os.getenv('ARCHIVE_PASS_DIR', 'data/04_archive/pass'))
        self.ARCHIVE_REJECT_DIR = get_abs_path(os.getenv('ARCHIVE_REJECT_DIR', 'data/04_archive/reject'))
        
        # Selenium 配置
        self.HEADLESS = os.getenv('HEADLESS', 'False').lower() == 'true'
        self.DOWNLOAD_TIMEOUT = int(os.getenv('DOWNLOAD_TIMEOUT', 300))
        self.PAGE_TIMEOUT = int(os.getenv('PAGE_TIMEOUT', 30))
        
        # 选择器配置
        self.LOGIN_URL = os.getenv('LOGIN_URL', 'https://www.wjx.cn/login.aspx')
        self.SELECTOR_USERNAME = os.getenv('SELECTOR_USERNAME', 'input[name="username"]')
        self.SELECTOR_PASSWORD = os.getenv('SELECTOR_PASSWORD', 'input[name="password"]')
        self.SELECTOR_LOGIN_BTN = os.getenv('SELECTOR_LOGIN_BTN', 'button[type="submit"]')
        self.SELECTOR_DOWNLOAD_EXCEL = os.getenv('SELECTOR_DOWNLOAD_EXCEL', '//a[contains(text(), "下载答卷")]')
        self.SELECTOR_DOWNLOAD_ATTACH = os.getenv('SELECTOR_DOWNLOAD_ATTACH', '//a[contains(text(), "下载附件")]')
        
        # FFmpeg 配置
        self.AUDIO_BITRATE = os.getenv('AUDIO_BITRATE', '128k')
        self.AUDIO_SAMPLE_RATE = int(os.getenv('AUDIO_SAMPLE_RATE', 44100))
        
        # MySQL 数据库配置
        self.DB_HOST = os.getenv('DB_HOST', 'localhost')
        self.DB_PORT = int(os.getenv('DB_PORT', 3306))
        self.DB_USER = os.getenv('DB_USER')
        self.DB_PASSWORD = os.getenv('DB_PASSWORD')
        self.DB_NAME = os.getenv('DB_NAME', 'along_test')
        self.DB_TABLE = os.getenv('DB_TABLE', 'wjx_audit_records_v2')
        self.DB_CONNECT_TIMEOUT = int(os.getenv('DB_CONNECT_TIMEOUT', 10))
        self.DB_READ_TIMEOUT = int(os.getenv('DB_READ_TIMEOUT', 30))
        self.DB_WRITE_TIMEOUT = int(os.getenv('DB_WRITE_TIMEOUT', 30))
        
        # 审核配置（保留用于兼容）
        self.UNIQUE_KEY_COLUMN = os.getenv('UNIQUE_KEY_COLUMN', '答卷ID')
        self.STATUS_COLUMN = os.getenv('STATUS_COLUMN', '审核状态')
        self.REMARK_COLUMN = os.getenv('REMARK_COLUMN', '审核备注')
        self.DEFAULT_STATUS = os.getenv('DEFAULT_STATUS', '待审核')
        
        # 日志配置
        self.LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
        self.LOG_FILE = os.getenv('LOG_FILE', 'wjx_pipeline.log')
        
        # 确保所有必要目录存在
        for dir_path in [self.DOWNLOAD_DIR, self.EXTRACTED_DIR, self.MP3_DIR, 
                        self.AUDIT_DIR, self.ARCHIVE_PASS_DIR, self.ARCHIVE_REJECT_DIR]:
            ensure_dir(dir_path)
    
    def get_survey_url(self):
        """获取问卷后台 URL"""
        template = os.getenv('SURVEY_BACKEND_URL', 'https://www.wjx.cn/vj/{survey_id}.aspx')
        return template.format(survey_id=self.WJX_SURVEY_ID)
    
    def validate(self):
        """验证必要配置是否填写"""
        required = ['WJX_USERNAME', 'WJX_PASSWORD', 'WJX_SURVEY_ID', 
                   'DB_HOST', 'DB_USER', 'DB_PASSWORD', 'DB_NAME']
        missing = [key for key in required if not getattr(self, key, None)]
        
        if missing:
            raise ValueError(f"配置文件缺少必要字段: {', '.join(missing)}")


# ========== 日志配置 ==========
def setup_logger(name='wjx_pipeline'):
    """设置日志系统"""
    config = Config()
    
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, config.LOG_LEVEL))
    
    # 避免重复添加 handler
    if logger.handlers:
        return logger
    
    # 格式化
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 控制台输出
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 文件输出
    log_file = get_project_root() / config.LOG_FILE
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger


# ========== 异常处理装饰器 ==========
def handle_exceptions(logger=None):
    """统一异常处理装饰器"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            log = logger or logging.getLogger('wjx_pipeline')
            try:
                return func(*args, **kwargs)
            except Exception as e:
                log.error(f"执行 {func.__name__} 时发生错误: {str(e)}", exc_info=True)
                raise
        return wrapper
    return decorator


# ========== FFmpeg 检测 ==========
def check_ffmpeg():
    """检测 FFmpeg 是否可用"""
    import subprocess
    try:
        result = subprocess.run(
            ['ffmpeg', '-version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.returncode == 0
    except FileNotFoundError:
        return False
    except Exception:
        return False


if __name__ == '__main__':
    # 测试配置加载
    config = Config()
    print(f"项目根目录: {get_project_root()}")
    print(f"下载目录: {config.DOWNLOAD_DIR}")
    print(f"FFmpeg 可用: {check_ffmpeg()}")
    
    # 测试日志
    logger = setup_logger()
    logger.info("工具模块测试成功")
