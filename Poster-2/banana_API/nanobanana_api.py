"""
Nano Banana 绘画API调用脚本
支持流式响应和轮询方式获取结果
"""

import requests
import json
import time
from typing import Optional, List, Dict, Any
from enum import Enum
import config


class Model(str, Enum):
    """支持的模型"""
    FAST = "nano-banana-fast"
    STANDARD = "nano-banana"
    PRO = "nano-banana-pro"
    PRO_VT = "nano-banana-pro-vt"
    PRO_CL = "nano-banana-pro-cl"
    PRO_VIP = "nano-banana-pro-vip"
    PRO_4K_VIP = "nano-banana-pro-4k-vip"


class AspectRatio(str, Enum):
    """支持的图像比例"""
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
    """支持的图像大小"""
    SIZE_1K = "1K"
    SIZE_2K = "2K"
    SIZE_4K = "4K"


class NanoBananaAPI:
    """Nano Banana API客户端"""
    
    def __init__(self, api_key: str, host: str = "https://grsai.dakka.com.cn", timeout: int = None):
        """
        初始化API客户端
        
        Args:
            api_key: API密钥
            host: 服务器地址（海外: https://grsaiapi.com, 国内: https://grsai.dakka.com.cn）
            timeout: 请求超时时间（秒，默认300秒）
        """
        self.api_key = api_key
        self.host = host.rstrip('/')
        self.base_url = f"{self.host}/v1/draw"
        self.timeout = timeout if timeout is not None else config.REQUEST_TIMEOUT
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        })
    
    def draw(
        self,
        prompt: str,
        model: str = Model.FAST,
        aspect_ratio: str = AspectRatio.AUTO,
        image_size: str = ImageSize.SIZE_1K,
        urls: Optional[List[str]] = None,
        webhook: Optional[str] = None,
        shut_progress: bool = False,
        use_stream: bool = True,
        poll_interval: float = 2.0
    ) -> Dict[str, Any]:
        """
        调用绘画接口
        
        Args:
            prompt: 提示词（必填）
            model: 模型名称（必填）
            aspect_ratio: 图像比例（选填，默认auto）
            image_size: 图像大小（选填，默认1K）
            urls: 参考图URL列表（选填）
            webhook: 回调地址（选填，如果填"-1"则立即返回id用于轮询）
            shut_progress: 关闭进度回复（选填，默认False）
            use_stream: 是否使用流式响应（默认True）
            poll_interval: 轮询间隔（秒，默认2秒）
        
        Returns:
            包含结果的字典
        """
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
        
        # 如果使用轮询方式（webhook="-1"），先获取id
        if webhook == "-1":
            response = self.session.post(url, json=payload)
            response.raise_for_status()
            result = response.json()
            if result.get("code") == 0:
                task_id = result["data"]["id"]
                return self._poll_result(task_id, poll_interval)
            else:
                raise Exception(f"API错误: {result.get('msg', 'Unknown error')}")
        
        # 流式响应
        if use_stream and not webhook:
            try:
                return self._handle_stream_response(url, payload)
            except Exception as e:
                # 如果流式响应失败，尝试使用轮询方式
                error_msg = str(e)
                print(f"\n流式响应出现问题: {error_msg}")
                
                # 检查是否已经有任务ID（从流式响应中获取的）
                if "id" in str(e) or "task" in error_msg.lower():
                    # 尝试从错误信息中提取ID（如果有）
                    import re
                    id_match = re.search(r'id["\']?\s*[:=]\s*["\']?([^"\'\s]+)', error_msg)
                    if id_match:
                        task_id = id_match.group(1)
                        print(f"检测到任务ID: {task_id}，切换到轮询方式...")
                        return self._poll_result(task_id, poll_interval)
                
                # 如果没有任务ID，重新提交请求获取ID
                print("重新提交请求，使用轮询方式获取结果...")
                payload_copy = payload.copy()
                payload_copy["webHook"] = "-1"
                response = self.session.post(url, json=payload_copy)
                response.raise_for_status()
                result = response.json()
                if result.get("code") == 0:
                    task_id = result["data"]["id"]
                    print(f"获取到任务ID: {task_id}")
                    return self._poll_result(task_id, poll_interval)
                else:
                    raise Exception(f"API错误: {result.get('msg', 'Unknown error')}")
        
        # 普通POST请求（需要webhook回调）
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        return response.json()
    
    def _handle_stream_response(self, url: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """处理流式响应"""
        last_result = None
        last_progress = 0
        no_progress_count = 0
        max_no_progress = 60  # 如果60秒没有进度更新，认为可能卡住了
        
        try:
            response = self.session.post(url, json=payload, stream=True, timeout=self.timeout)
            response.raise_for_status()
            
            # 设置读取超时
            for line in response.iter_lines(chunk_size=1, decode_unicode=False):
                if line:
                    try:
                        # 尝试解析JSON
                        decoded = line.decode('utf-8').strip()
                        
                        # 跳过空行和注释
                        if not decoded or decoded.startswith(':'):
                            continue
                        
                        # 处理SSE格式 (data: {...})
                        if decoded.startswith('data: '):
                            decoded = decoded[6:]  # 移除 'data: ' 前缀
                        elif decoded.startswith('data:'):
                            decoded = decoded[5:]
                        
                        # 跳过空数据
                        if not decoded or decoded == '[DONE]':
                            continue
                        
                        data = json.loads(decoded)
                        last_result = data
                        
                        # 检查进度更新
                        current_progress = data.get("progress", 0)
                        if current_progress > last_progress:
                            last_progress = current_progress
                            no_progress_count = 0
                        else:
                            no_progress_count += 1
                        
                        # 打印进度
                        if "progress" in data:
                            status = data.get('status', 'unknown')
                            print(f"进度: {data['progress']}% - 状态: {status}")
                            
                            # 如果长时间没有进度更新，提示用户
                            if no_progress_count > 30:  # 约30秒
                                print("提示: 进度更新较慢，请耐心等待...")
                                no_progress_count = 0  # 重置计数器
                        
                        # 如果完成，返回结果
                        if data.get("status") == "succeeded":
                            return data
                        elif data.get("status") == "failed":
                            failure_reason = data.get('failure_reason', 'Unknown')
                            error = data.get('error', '')
                            raise Exception(f"生成失败: {failure_reason} - {error}")
                    
                    except json.JSONDecodeError as e:
                        # 打印原始数据用于调试
                        if decoded:
                            print(f"警告: 无法解析JSON数据: {decoded[:100]}")
                        continue
                    except Exception as e:
                        print(f"处理流数据时出错: {e}")
                        continue
            
            # 如果流结束但没有成功状态，返回最后的结果
            if last_result:
                return last_result
            else:
                raise Exception("流式响应意外结束，未收到有效数据")
        
        except requests.exceptions.Timeout:
            # 如果超时，尝试使用轮询方式获取结果
            if last_result and "id" in last_result:
                print("\n流式响应超时，切换到轮询方式获取结果...")
                return self._poll_result(last_result["id"], config.POLL_INTERVAL)
            raise Exception("请求超时，且未获取到任务ID，请稍后重试")
        except requests.exceptions.RequestException as e:
            # 如果网络错误但有任务ID，尝试轮询
            if last_result and "id" in last_result:
                print(f"\n网络请求失败: {e}")
                print("尝试使用轮询方式获取结果...")
                return self._poll_result(last_result["id"], config.POLL_INTERVAL)
            raise Exception(f"网络请求失败: {e}")
    
    def get_result(self, task_id: str) -> Dict[str, Any]:
        """
        获取任务结果
        
        Args:
            task_id: 任务ID
        
        Returns:
            包含结果的字典
        """
        url = f"{self.base_url}/result"
        payload = {"id": task_id}
        
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        result = response.json()
        
        if result.get("code") == 0:
            return result["data"]
        elif result.get("code") == -22:
            raise Exception("任务不存在")
        else:
            raise Exception(f"API错误: {result.get('msg', 'Unknown error')}")
    
    def _poll_result(self, task_id: str, interval: float = None, max_attempts: int = None) -> Dict[str, Any]:
        """
        轮询获取结果
        
        Args:
            task_id: 任务ID
            interval: 轮询间隔（秒），如果为None则使用config中的配置
            max_attempts: 最大尝试次数，如果为None则使用config中的配置
        
        Returns:
            包含结果的字典
        """
        if interval is None:
            interval = config.POLL_INTERVAL
        if max_attempts is None:
            max_attempts = config.MAX_POLL_ATTEMPTS
        
        for attempt in range(max_attempts):
            try:
                result = self.get_result(task_id)
                status = result.get("status")
                progress = result.get("progress", 0)
                
                print(f"轮询中... 进度: {progress}% - 状态: {status}")
                
                if status == "succeeded":
                    return result
                elif status == "failed":
                    raise Exception(f"生成失败: {result.get('failure_reason', 'Unknown')} - {result.get('error', '')}")
                
                time.sleep(interval)
            
            except Exception as e:
                if "任务不存在" in str(e):
                    raise e
                print(f"轮询错误: {e}, 重试中...")
                time.sleep(interval)
        
        raise Exception("轮询超时，请稍后手动查询结果")


def get_user_input() -> Optional[str]:
    """
    获取用户输入的提示词
    支持多行输入，输入END结束
    """
    print("\n" + "=" * 60)
    print("请输入你想生成的图片描述（支持多行，输入END结束）:")
    print("=" * 60)
    
    lines = []
    while True:
        try:
            line = input()
            if line.strip().upper() == "END":
                break
            lines.append(line)
        except (EOFError, KeyboardInterrupt):
            print("\n输入已取消")
            return None
    
    prompt = "\n".join(lines).strip()
    if not prompt:
        print("提示词不能为空！")
        return None
    
    return prompt


def print_image_urls(results: List[Dict[str, Any]]):
    """
    打印图片URL链接（可点击格式）
    """
    print("\n" + "=" * 60)
    print("生成成功！图片链接如下（可直接点击打开）:")
    print("=" * 60)
    
    for idx, item in enumerate(results, 1):
        url = item.get('url', '')
        content = item.get('content', '')
        
        print(f"\n【图片 {idx}】")
        if content:
            print(f"描述: {content}")
        print(f"URL: {url}")
        # 在Windows终端中，URL通常可以直接点击
        # 为了更好的显示，我们直接打印URL，大多数终端会自动识别为可点击链接
        print()


def main():
    """交互式使用"""
    # 从config.py读取配置
    try:
        api = NanoBananaAPI(api_key=config.API_KEY, host=config.HOST)
    except Exception as e:
        print(f"初始化API客户端失败: {e}")
        print("请检查config.py中的API_KEY和HOST配置是否正确")
        return
    
    print("\n" + "=" * 60)
    print("Nano Banana 图片生成工具")
    print("=" * 60)
    print(f"当前配置:")
    print(f"  模型: {config.DEFAULT_MODEL}")
    print(f"  图片大小: {config.DEFAULT_IMAGE_SIZE}")
    print(f"  图像比例: {config.DEFAULT_ASPECT_RATIO}")
    print(f"  流式响应: {config.USE_STREAM}")
    
    while True:
        # 获取用户输入
        prompt = get_user_input()
        if prompt is None:
            continue
        
        print(f"\n提示词: {prompt}")
        print("\n开始生成图片，请稍候...")
        
        try:
            # 调用API生成图片
            result = api.draw(
                prompt=prompt,
                model=config.DEFAULT_MODEL,
                aspect_ratio=config.DEFAULT_ASPECT_RATIO,
                image_size=config.DEFAULT_IMAGE_SIZE,
                urls=config.REFERENCE_URLS,
                use_stream=config.USE_STREAM,
                shut_progress=config.SHUT_PROGRESS
            )
            
            if result.get("status") == "succeeded":
                # 打印图片URL
                print_image_urls(result.get("results", []))
            elif result.get("status") == "failed":
                failure_reason = result.get("failure_reason", "Unknown")
                error = result.get("error", "")
                print(f"\n生成失败: {failure_reason}")
                if error:
                    print(f"错误详情: {error}")
            else:
                print(f"\n未知状态: {result.get('status')}")
        
        except Exception as e:
            print(f"\n错误: {e}")
        
        # 询问是否继续
        print("\n" + "-" * 60)
        try:
            continue_input = input("是否继续生成？(y/n，直接回车默认y): ").strip().lower()
            if continue_input and continue_input not in ['y', 'yes', '']:
                print("感谢使用！")
                break
        except (EOFError, KeyboardInterrupt):
            print("\n\n感谢使用！")
            break


if __name__ == "__main__":
    main()

