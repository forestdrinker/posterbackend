import os
import re
import requests
import json
import pandas as pd
from pydub import AudioSegment
from tenacity import retry, stop_after_attempt, wait_fixed
from datetime import datetime
import yt_dlp
from volcengine.sign import signer

# 导入配置
try:
    import config
except ImportError:
    print("错误: 未找到 config.py 文件，请先配置 API Key。")
    exit(1)

# 创建临时目录
if not os.path.exists(config.AUDIO_TEMP_DIR):
    os.makedirs(config.AUDIO_TEMP_DIR)

# ---------------------- 1. 火山引擎 API 签名与调用 ----------------------
def get_volc_headers():
    sig = signer.Signer()
    sig.AppKey = config.VOLC_ACCESS_KEY
    sig.AppSecret = config.VOLC_SECRET_KEY
    headers = {"Content-Type": "application/json"}
    return sig, headers

@retry(stop=stop_after_attempt(3), wait=wait_fixed(2))
def audio2text(audio_file_path):
    """音频转文字：调用豆包 ASR API"""
    if config.VOLC_ACCESS_KEY == "你的火山引擎API Key":
         return "错误: 请在 config.py 中配置正确的 API Key"
         
    with open(audio_file_path, "rb") as f:
        audio_data = f.read()
    
    req_body = {
        "Audio": audio_data.hex(),
        "Format": config.ASR_FORMAT,
        "Model": config.ASR_MODEL,
        "Language": "zh-CN"
    }
    
    sig, headers = get_volc_headers()
    url = config.VOLC_ENDPOINT + "/api/asr/v1/recognize"
    req = signer.HttpRequest("POST", url, headers, json.dumps(req_body))
    sig.Sign(req)
    
    response = requests.post(req.url, headers=req.headers, data=req.body)
    
    if response.status_code == 200:
        res = response.json()
        if res.get("Code") == 0 and res.get("Result"):
            return res["Result"][0]["Transcript"]
    
    print(f"ASR 转写失败: {response.text}")
    return ""

# ---------------------- 2. 解析链接 & 提取音频 (优化版) ----------------------
def extract_audio(url):
    """使用 yt-dlp 解析并下载音频流"""
    try:
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': os.path.join(config.AUDIO_TEMP_DIR, '%(title)s.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = info.get('title', '未知视频')
            title = re.sub(r'[\/:*?"<>|]', "", title)[:20]
            
            orig_file = ydl.prepare_filename(info)
            # 转换为 mp3 以适配 ASR API
            mp3_path = os.path.join(config.AUDIO_TEMP_DIR, f"{title}_{int(datetime.now().timestamp())}.mp3")
            
            audio = AudioSegment.from_file(orig_file)
            audio.export(mp3_path, format="mp3")
            
            # 删除原下载文件
            if os.path.exists(orig_file):
                os.remove(orig_file)
                
            return title, mp3_path
            
    except Exception as e:
        print(f"解析失败: {url} | 错误: {str(e)[:100]}")
        return "", ""

# ---------------------- 3. 批量处理 ----------------------
def batch_process(url_file):
    if not os.path.exists(url_file):
        print(f"未找到输入文件: {url_file}")
        return

    with open(url_file, "r", encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip()]

    results = []
    print(f"开始处理 {len(urls)} 个链接...")

    for idx, url in enumerate(urls, 1):
        print(f"[{idx}/{len(urls)}] 正在处理: {url}")
        
        title, audio_path = extract_audio(url)
        if not audio_path:
            results.append([url, "失败", "无法获取音频"])
            continue
            
        caption = audio2text(audio_path)
        
        # 清理
        if os.path.exists(audio_path):
            os.remove(audio_path)
            
        results.append([url, title, caption if caption else "转写内容为空"])
        print(f"完成: {title}")

    # 保存
    df = pd.DataFrame(results, columns=["链接", "标题", "文案"])
    df.to_csv(config.SAVE_PATH, index=False, encoding="utf-8-sig")
    print(f"\n✅ 任务完成！结果已保存至: {config.SAVE_PATH}")

if __name__ == "__main__":
    batch_process("douyin_urls.txt")
