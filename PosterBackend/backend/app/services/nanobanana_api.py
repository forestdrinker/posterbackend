"""
Nano Banana 绘画API调用脚本
支持流式响应和轮询方式获取结�?
"""

import requests
import json
import time
from typing import Optional, List, Dict, Any
from enum import Enum
from app.config import settings


class Model(str, Enum):
    """支持的模�?""
    FAST = "nano-banana-fast"
    STANDARD = "nano-banana"
    PRO = "nano-banana-pro"
    PRO_VT = "nano-banana-pro-vt"
    PRO_CL = "nano-banana-pro-cl"
    PRO_VIP = "nano-banana-pro-vip"
    PRO_4K_VIP = "nano-banana-pro-4k-vip"


class AspectRatio(str, Enum):
    """支持的图像比�?""
    AUTO = "auto"
    SQUARE = "1:1"
    LANDSCAPE_16_9 = "16:9"
    PORTRAIT_9_16 = "9:16"
    LANDSCAPE_4_3 = "4:3"
    PORTRAIT_3_4 = "3:4"
    LANDSCAPE_3_2 = "3:2"
    PORTRAIT_2_3 = "2:3"
    LANDSCAPE_5_4 = "5:4"
    PORTRAIT_4_5 = "4:5"
    ULTRAWIDE_21_9 = "21:9"


class ImageSize(str, Enum):
    """支持的图像大�?""
    SIZE_1K = "1K"
    SIZE_2K = "2K"
    SIZE_4K = "4K"


class NanoBananaAPI:
    """Nano Banana API客户�?""
    
    def __init__(self, api_key: str = None, host: str = None, timeout: int = None):
        """
        初始化API客户�?
        
        Args:
            api_key: API密钥
            host: 服务器地址
            timeout: 请求超时时间
        """
        self.api_key = api_key or settings.BANANA_API_KEY
        self.host = (host or settings.BANANA_HOST).rstrip('/')
        self.base_url = f"{self.host}/v1/draw"
        self.timeout = timeout if timeout is not None else settings.BANANA_REQUEST_TIMEOUT
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        })
    
    def draw(
        self,
        prompt: str,
        model: str = None,
        aspect_ratio: str = None,
        image_size: str = None,
        urls: Optional[List[str]] = None,
        webhook: Optional[str] = None,
        shut_progress: bool = False,
        use_stream: bool = True,
        poll_interval: float = None
    ) -> Dict[str, Any]:
        """
        调用绘画接口
        """
        model = model or settings.BANANA_DEFAULT_MODEL
        aspect_ratio = aspect_ratio or settings.BANANA_DEFAULT_ASPECT_RATIO
        image_size = image_size or settings.BANANA_DEFAULT_IMAGE_SIZE
        poll_interval = poll_interval or settings.BANANA_POLL_INTERVAL

        url = f"{self.base_url}/nano-banana"
        
        payload = {
            "model": model,
            "prompt": prompt,
            "aspectRatio": aspect_ratio,
            "imageSize": image_size,
            "shutProgress": shut_progress
        }
        
        if urls:
            payload["urls"] = urls
        
        if webhook:
            payload["webHook"] = webhook
        
        if webhook == "-1":
            response = self.session.post(url, json=payload)
            response.raise_for_status()
            result = response.json()
            if result.get("code") == 0:
                task_id = result["data"]["id"]
                return self._poll_result(task_id, poll_interval)
            else:
                raise Exception(f"API错误: {result.get('msg', 'Unknown error')}")
        
        if use_stream and not webhook:
            try:
                return self._handle_stream_response(url, payload)
            except Exception as e:
                error_msg = str(e)
                print(f"\n流式响应出现问题: {error_msg}")
                
                if "id" in str(e) or "task" in error_msg.lower():
                    import re
                    id_match = re.search(r'id["\']?\s*[:=]\s*["\']?([^"\'\s]+)', error_msg)
                    if id_match:
                        task_id = id_match.group(1)
                        print(f"检测到任务ID: {task_id}，切换到轮询方式...")
                        return self._poll_result(task_id, poll_interval)
                
                print("重新提交请求，使用轮询方式获取结�?..")
                payload_copy = payload.copy()
                payload_copy["webHook"] = "-1"
                response = self.session.post(url, json=payload_copy)
                response.raise_for_status()
                result = response.json()
                if result.get("code") == 0:
                    task_id = result["data"]["id"]
                    return self._poll_result(task_id, poll_interval)
                else:
                    raise Exception(f"API错误: {result.get('msg', 'Unknown error')}")
        
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        return response.json()
    
    def _handle_stream_response(self, url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """处理流式响应"""
        last_result = None
        last_progress = 0
        no_progress_count = 0
        
        try:
            response = self.session.post(url, json=payload, stream=True, timeout=self.timeout)
            response.raise_for_status()
            
            for line in response.iter_lines(chunk_size=1, decode_unicode=False):
                if line:
                    try:
                        decoded = line.decode('utf-8').strip()
                        if not decoded or decoded.startswith(':'):
                            continue
                        
                        if decoded.startswith('data: '):
                            decoded = decoded[6:]
                        elif decoded.startswith('data:'):
                            decoded = decoded[5:]
                        
                        if not decoded or decoded == '[DONE]':
                            continue
                        
                        data = json.loads(decoded)
                        last_result = data
                        
                        current_progress = data.get("progress", 0)
                        if current_progress > last_progress:
                            last_progress = current_progress
                            no_progress_count = 0
                        else:
                            no_progress_count += 1
                        
                        if "progress" in data:
                            status = data.get('status', 'unknown')
                            print(f"进度: {data['progress']}% - 状�? {status}")
                        
                        if data.get("status") == "succeeded":
                            return data
                        elif data.get("status") == "failed":
                            failure_reason = data.get('failure_reason', 'Unknown')
                            error = data.get('error', '')
                            raise Exception(f"生成失败: {failure_reason} - {error}")
                    
                    except json.JSONDecodeError:
                        continue
            
            if last_result:
                return last_result
            else:
                raise Exception("流式响应意外结束，未收到有效数据")
        
        except requests.exceptions.Timeout:
            if last_result and "id" in last_result:
                return self._poll_result(last_result["id"], settings.BANANA_POLL_INTERVAL)
            raise Exception("请求超时，且未获取到任务ID")
        except requests.exceptions.RequestException as e:
            if last_result and "id" in last_result:
                return self._poll_result(last_result["id"], settings.BANANA_POLL_INTERVAL)
            raise Exception(f"网络请求失败: {e}")
    
    def get_result(self, task_id: str) -> Dict[str, Any]:
        url = f"{self.base_url}/result"
        payload = {"id": task_id}
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        result = response.json()
        if result.get("code") == 0:
            return result["data"]
        else:
            raise Exception(f"API错误: {result.get('msg', 'Unknown error')}")
    
    def _poll_result(self, task_id: str, interval: float = None, max_attempts: int = None) -> Dict[str, Any]:
        interval = interval or settings.BANANA_POLL_INTERVAL
        max_attempts = max_attempts or settings.BANANA_MAX_POLL_ATTEMPTS
        
        for attempt in range(max_attempts):
            try:
                result = self.get_result(task_id)
                status = result.get("status")
                print(f"轮询�?.. 进度: {result.get('progress', 0)}% - 状�? {status}")
                
                if status == "succeeded":
                    return result
                elif status == "failed":
                    failure_reason = result.get('failure_reason', 'Unknown')
                    error_msg = result.get('error', '')
                    print(f"�?生成失败: {failure_reason} - {error_msg}")
                    raise Exception(f"生成失败: {failure_reason} - {error_msg}")
                
                time.sleep(interval)
            except Exception as e:
                # If it's the exception we just raised, re-raise it to break the loop
                if "生成失败" in str(e):
                    raise e
                if "任务不存�? in str(e):
                    raise e
                print(f"轮询异常: {e}, 重试�?..")
                time.sleep(interval)
        
        raise Exception("轮询超时")
