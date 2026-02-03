"""
Nano Banana API 配置文件
请在此文件中配置你的API密钥和其他参数
"""

# ==================== API配置 ====================
# API密钥（必填）
API_KEY = "sk-c30e7ee1eed648a4b72a2cbb03725c14"  # 请替换为你的实际API密钥

# 服务器地址
# 海外: https://grsaiapi.com
# 国内直连: https://grsai.dakka.com.cn
HOST = "https://grsai.dakka.com.cn"  # 已配置为国内直连地址

# ==================== 默认模型配置 ====================
# 支持的模型:
# - "nano-banana-fast"          # 快速模型
# - "nano-banana"                # 标准模型
# - "nano-banana-pro"            # 专业模型
# - "nano-banana-pro-vt"         # 专业VT模型
# - "nano-banana-pro-cl"         # 专业CL模型
# - "nano-banana-pro-vip"        # 专业VIP模型（只支持1K、2K）
# - "nano-banana-pro-4k-vip"     # 专业4K VIP模型（只支持4K）
DEFAULT_MODEL = "nano-banana-pro"

# ==================== 默认图片配置 ====================
# 默认图像比例
# 支持的比例: "auto", "1:1", "16:9", "9:16", "4:3", "3:4", "3:2", "2:3", "5:4", "4:5", "21:9"
DEFAULT_ASPECT_RATIO = "9:16"

# 默认图像大小
# 支持的大小: "1K", "2K", "4K"
# 注意: nano-banana-pro-vip 只支持 1K、2K
#       nano-banana-pro-4k-vip 只支持 4K
DEFAULT_IMAGE_SIZE = "4K"

# ==================== 请求配置 ====================
# 是否使用流式响应（推荐True，可以实时看到进度）
USE_STREAM = True

# 是否关闭进度回复（直接返回最终结果，建议搭配webhook使用）
SHUT_PROGRESS = False

# 请求超时时间（秒，默认300秒，即5分钟）
REQUEST_TIMEOUT = 300

# 轮询间隔（秒），仅在webhook="-1"时使用
POLL_INTERVAL = 2.0

# 轮询最大尝试次数（默认300次，即10分钟）
MAX_POLL_ATTEMPTS = 300

# ==================== Webhook配置 ====================
# 回调地址（选填）
# 如果填"-1"，则立即返回id用于轮询
# 如果填实际URL，则通过POST请求回调该地址
WEBHOOK = None  # 例如: "https://your-webhook-url.com/callback" 或 "-1"

# ==================== 参考图配置 ====================
# 参考图URL列表（选填）
# 可以是图片URL或Base64编码
REFERENCE_URLS = None  # 例如: ["https://example.com/image.png"]

