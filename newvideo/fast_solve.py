import os
import sys
import re
import json
import time
import hashlib
import hmac
import subprocess
from datetime import datetime
import urllib.request
import urllib.parse

def get_real_url(url):
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req) as resp:
        return resp.geturl()

# 1. 强制将当前目录加入环境，确保能搜到 requests, yt_dlp 等
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 也可以直接引用 config
try:
    import config
except:
    class config:
        VOLC_ACCESS_KEY = "AKLTOTRkMGZiZTk1YzUxNDE4ZTg4YTVlOGM5NjZiMzdmMmI"
        VOLC_SECRET_KEY = "WXpjM09USmxZMlV4WldNek5EQmtPRGcwTWpCa09UZzJNVEExWW1RNVlUSQ=="
        VOLC_ENDPOINT = "asr.volcengineapi.com" # 注意这里去掉 https://
        ASR_FORMAT = "mp3"
        ASR_MODEL = "chinese_ordinary"

# ---------------------- 核心：火山引擎 API V4 签名 (手写版，无需 SDK) ----------------------
def sign_v4(method, host, path, params, body, ak, sk, service="asr", region="cn-north-1"):
    t = datetime.utcnow()
    amz_date = t.strftime('%Y%m%dT%H%M%SZ')
    datestamp = t.strftime('%Y%m%d')
    
    canonical_uri = path
    canonical_querystring = urllib.parse.urlencode(sorted(params.items()))
    payload_hash = hashlib.sha256(body.encode('utf-8')).hexdigest()
    
    canonical_headers = f'host:{host}\nx-content-sha256:{payload_hash}\nx-date:{amz_date}\n'
    signed_headers = 'host;x-content-sha256;x-date'
    
    canonical_request = f"{method}\n{canonical_uri}\n{canonical_querystring}\n{canonical_headers}\n{signed_headers}\n{payload_hash}"
    
    algorithm = 'HMAC-SHA256'
    credential_scope = f"{datestamp}/{region}/{service}/request"
    string_to_sign = f"{algorithm}\n{amz_date}\n{credential_scope}\n{hashlib.sha256(canonical_request.encode('utf-8')).hexdigest()}"
    
    def sign(key, msg): return hmac.new(key, msg.encode('utf-8'), hashlib.sha256).digest()
    def get_signature_key(key, date, region, service):
        k_date = sign(('V4' + key).encode('utf-8'), date)
        k_region = sign(k_date, region)
        k_service = sign(k_region, service)
        k_signing = sign(k_service, 'request')
        return k_signing
    
    signing_key = get_signature_key(sk, datestamp, region, service)
    signature = hmac.new(signing_key, string_to_sign.encode('utf-8'), hashlib.sha256).hexdigest()
    
    return {
        'Authorization': f"{algorithm} Credential={ak}/{credential_scope}, SignedHeaders={signed_headers}, Signature={signature}",
        'X-Date': amz_date,
        'X-Content-Sha256': payload_hash,
        'Content-Type': 'application/json'
    }

def asr_recognize(audio_path):
    print(f"正在识别音频: {audio_path}...")
    with open(audio_path, "rb") as f:
        audio_hex = f.read().hex()
    
    body_dict = {
        "Audio": audio_hex,
        "Format": config.ASR_FORMAT,
        "Model": config.ASR_MODEL,
        "Language": "zh-CN"
    }
    body_json = json.dumps(body_dict)
    
    host = "asr.volcengineapi.com"
    path = "/api/asr/v1/recognize"
    headers = sign_v4("POST", host, path, {}, body_json, config.VOLC_ACCESS_KEY, config.VOLC_SECRET_KEY)
    
    req = urllib.request.Request(f"https://{host}{path}", data=body_json.encode('utf-8'), headers=headers)
    try:
        with urllib.request.urlopen(req) as f:
            resp = json.loads(f.read().decode('utf-8'))
            if resp.get("Code") == 0:
                return resp["Result"][0]["Transcript"]
            else:
                print(f"识别错误: {resp}")
    except Exception as e:
        print(f"请求失败: {e}")
    return ""

# ---------------------- 提取逻辑 (调用系统 ffmpeg) ----------------------
def solve_video(url):
    url = get_real_url(url)
    print(f"正在解析真实链接: {url}")
    timestamp = int(time.time())
    output_mp3 = f"temp_{timestamp}.mp3"
    
    try:
        import yt_dlp
        ydl_opts = {
            'format': 'bestaudio/best',
            'user_agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1',
            'http_headers': {
                'Referer': 'https://www.douyin.com/',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            },
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'outtmpl': f'temp_{timestamp}.%(ext)s',
            'quiet': True
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        
        # 识别
        text = asr_recognize(output_mp3)
        
        # 清理
        if os.path.exists(output_mp3):
             os.remove(output_mp3)
             
        return text
    except Exception as e:
        print(f"处理失败: {e}")
        # 备选方案：尝试 Subprocess
        try:
            cmd = [sys.executable, "-m", "yt_dlp", "-x", "--audio-format", "mp3", "-o", f"temp_{timestamp}.%(ext)s", url]
            subprocess.run(cmd, check=True, capture_output=True)
            text = asr_recognize(output_mp3)
            if os.path.exists(output_mp3): os.remove(output_mp3)
            return text
        except:
            return "全部重试失败"

if __name__ == "__main__":
    test_url = "https://v.douyin.com/0CdXkbly4Yg/"
    result = solve_video(test_url)
    print("\n" + "="*50)
    print(f"识别结果:\n{result}")
    print("="*50)
