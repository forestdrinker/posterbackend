"""
配置管理模块
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # 阿里百炼配置
    ALIYUN_API_KEY = os.getenv("ALIYUN_API_KEY", "sk-31b5a723b24843a088edc671a0e3bc30")
    ALIYUN_ASR_MODEL = "paraformer-v2"
    ALIYUN_ASR_URL = "https://dashscope.aliyunapi.com/api/v1/services/audio/asr/transcription"
    
    # DeepSeek 配置（金山云 - 胡超提供）
    DEEPSEEK_API_URL = os.getenv("DEEPSEEK_API_URL", "https://kspmas.ksyun.com/v1/chat/completions")
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "44fe3006-e261-4e82-bc5e-2b13faf8712c")
    DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-r1-0528")
    DEEPSEEK_TEMPERATURE = 0.8
    
    # 质检 API 配置（金山云 - 宇德提供）
    QUALITY_CHECK_API_URL = os.getenv("QUALITY_CHECK_API_URL", "http://27.159.92.156:5555/check")
    QUALITY_CHECK_API_KEY = os.getenv("QUALITY_CHECK_API_KEY", "")  # 如果需要的话

    # 飞书配置 (新架构)
    LARK_APP_ID = os.getenv("LARK_APP_ID", "")
    LARK_APP_SECRET = os.getenv("LARK_APP_SECRET", "")

    # Coze 配置 (客户端主动模式)
    COZE_API_TOKEN = os.getenv("COZE_API_TOKEN", "")
    COZE_WORKFLOW_ID = os.getenv("COZE_WORKFLOW_ID", "")
    COZE_WRITE_WORKFLOW_ID = os.getenv("COZE_WRITE_WORKFLOW_ID", "")
    
    # Coze Start Node Arguments (Defaults)
    COZE_SPREADSHEET_TOKEN = "FchmsBwBjhQRkxtYaXOcPD7VnXf"
    COZE_SHEET_ID = "011cf4"
    COZE_START_ROW = 2
    COZE_NUM_ROW = 50
    COZE_SERVICE_URL = "http://localhost:8000"

    
    # 静态文件服务器配置（待补充）
    STATIC_UPLOAD_URL = os.getenv("STATIC_UPLOAD_URL", "")  # 问宇德
    STATIC_UPLOAD_KEY = os.getenv("STATIC_UPLOAD_KEY", "")  # 问宇德
    STATIC_BASE_URL = os.getenv("STATIC_BASE_URL", "")  # 问宇德

    # 火山引擎 (豆包) 配置 - 已由用户确认方案
    VOLC_ARK_API_KEY = os.getenv("VOLC_ARK_API_KEY", "c5df2ceb-a383-4f1e-9357-e84547e7aa6d")
    VOLC_ARK_ENDPOINT = os.getenv("VOLC_ARK_ENDPOINT", "doubao-seed-1-8-251228")
    VOLC_ARK_URL = "https://ark.cn-beijing.volces.com/api/v3/responses"

    
    # 服务配置

    HOST = os.getenv("HOST", "0.0.0.0")
    PORT = int(os.getenv("PORT", 8000))
    DEBUG = os.getenv("DEBUG", "False").lower() == "true"
    
    # 文件路径
    TEMP_DIR = os.path.join(os.path.dirname(__file__), "temp")
    MAX_VIDEO_SIZE_MB = 500  # 最大视频大小
    DOWNLOAD_TIMEOUT = 300  # 下载超时（秒）
    
    # 文案仿写 Prompt
    REWRITE_PROMPT_TEMPLATE = """你是一个短视频文案专家。请阅读以下原始文案：
{original_text}

请对其进行仿写，要求：
1. 保持原意但语言更接地气
2. 适合口播，断句短促
3. 去除无意义的语气词
4. 保持吸引力和传播性
5. 控制在 200 字以内

直接输出仿写后的文案，不要其他解释。"""


config = Config()
