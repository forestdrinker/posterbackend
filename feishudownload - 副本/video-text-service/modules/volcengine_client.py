import os
import sys

# 修复某些环境下 SDK 安装路径无法自动识别的问题
user_site_path = r"c:\users\gtl35\appdata\roaming\python\python38\site-packages"
if user_site_path not in sys.path:
    sys.path.append(user_site_path)

from volcengine.ark import Ark
from utils.logger import logger
from config import config

class VolcengineClient:
    def __init__(self):
        self.api_key = config.VOLC_ARK_API_KEY
        self.endpoint = config.VOLC_ARK_ENDPOINT
        # 官方 SDK 初始化
        # 显式清除代理环境变量，确保连接稳定性
        os.environ["HTTP_PROXY"] = ""
        os.environ["HTTPS_PROXY"] = ""
        
        self.client = Ark(
            base_url="https://ark.cn-beijing.volces.com/api/v3",
            api_key=self.api_key
        )


    def transcribe(self, video_url: str) -> str:
        """
        使用官方 SDK 调用豆包多模态大模型从视频 URL 提取文案
        """
        if not self.api_key:
            raise ValueError("未配置 VOLC_ARK_API_KEY")

        logger.info(f"🚀 [SDK] 发起豆包多模态任务: {video_url}")
        
        try:
            # 采用流式输出以确保多模态任务的稳定性
            completion = self.client.chat.completions.create(
                model=self.endpoint,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "input_video",
                                "video_url": {
                                    "url": video_url
                                }
                            },
                            {
                                "type": "input_text",
                                "text": "提取视频中的完整文案，包括所有对话和旁白。直接输出文案内容，不要其他解释。"
                            }
                        ]
                    }
                ],
                stream=True
            )

            full_content = ""
            for chunk in completion:
                if chunk.choices and chunk.choices[0].delta.content:
                    content_delta = chunk.choices[0].delta.content
                    full_content += content_delta
            
            if full_content:
                logger.info(f"✅ [SDK] 文案提取成功 (长度: {len(full_content)})")
                return full_content.strip()
            
            logger.warning("⚠️ [SDK] 识别结果为空")
            return ""
            
        except Exception as e:
            logger.error(f"💥 [SDK] 识别过程发生异常: {str(e)}")
            raise

# 单例导出
volcengine_client = VolcengineClient()
