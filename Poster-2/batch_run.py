import csv
import os
import time
import requests
import json
import re
import hashlib
import math
from cozepy import COZE_CN_BASE_URL, Coze, TokenAuth
import urllib3
import sys

# Add banana_api_2 to path so we can import from it
sys.path.append(os.path.join(os.path.dirname(__file__), 'banana_api_2'))
from banana_client_helper import BananaClient
from config_manager import config_manager

# Disable insecure request warnings for proxy bypassing
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# --- Configuration ---
coze_api_token = 'pat_mEKhM108dfitAlqUnYl1eAKPExtT2SO8sRSNp5ZUWlgnUasNVACMOH5JjSY6JG7a'
workflow_id = "7597770967998251059"
API_BASE = "https://api.coze.cn/v1"


coze = Coze(auth=TokenAuth(token=coze_api_token), base_url=COZE_CN_BASE_URL)

# Initialize Banana Client
banana_api_key = config_manager.get_api_key()
# Ensure we have a key, if not try to load from config.json directly if needed or just rely on manager
if not banana_api_key:
    print("⚠️ Warning: Banana API Key not found in config. Please configure it in the GUI or config.json.")

banana_client = BananaClient(api_key=banana_api_key)


OUT_DIR = "outputs"
RAW_DIR = "raw_outputs" # 独立的文件夹存储 halfput
TEMP_DIR = "temp_images"

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)

headers = {
    "Authorization": f"Bearer {coze_api_token}",
}

def safe_name(s):
    """Sanitize filename for Windows"""
    # Replace invalid chars AND whitespace/newlines with underscore
    return re.sub(r'[\\/:*?"<>|\s]+', "_", s)[:80]

def download(url: str, path: str):
    try:
        r = requests.get(url, timeout=120, verify=False) # Disable SSL verify
        r.raise_for_status()
        with open(path, "wb") as f:
            f.write(r.content)
    except Exception as e:
        print(f"❌ Download failed for {path}: {e}")

def download_or_use_local(path_or_url):
    """
    If input is a URL, download it to a temp file.
    If input is a local file path, verify it exists.
    Returns: Local file path to be uploaded.
    """
    path_or_url = path_or_url.strip()
    
    if os.path.exists(path_or_url):
        return path_or_url
    
    if path_or_url.startswith("http"):
        h = hashlib.md5(path_or_url.encode()).hexdigest()
        ext = ".png"
        if ".jpg" in path_or_url: ext = ".jpg"
        if ".jpeg" in path_or_url: ext = ".jpeg"
        
        local_path = os.path.join(TEMP_DIR, f"{h}{ext}")
        
        if os.path.exists(local_path):
            print(f"  🔹 Using cached image: {local_path}")
            return local_path
            
        print(f"  ⬇️ Downloading resource: {path_or_url[:30]}...")
        try:
            r = requests.get(path_or_url, timeout=30, verify=False)
            r.raise_for_status()
            with open(local_path, "wb") as f:
                f.write(r.content)
            return local_path
        except Exception as e:
            raise RuntimeError(f"Download failed: {e}")
            
    raise FileNotFoundError(f"Input is neither a local file nor a reachable URL: {path_or_url}")

def upload_file_if_needed(file_path: str) -> dict:
    """
    Checks if the path is a local file. If so, uploads to Coze and returns file object.
    If it's a URL, returns it as is.
    """
    # Simple URL check
    if file_path.startswith("http://") or file_path.startswith("https://"):
        return file_path
    
    # It might be a local path string
    if os.path.exists(file_path):
        print(f"⬆️ Uploading local file: {file_path}")
        try:
            file_obj = coze.files.upload(file=open(file_path, "rb"))
            file_id = file_obj.id 
            print(f"✅ Uploaded. File ID: {file_id}")
            return {"type": "image", "file_id": file_id}
        except Exception as e:
            print(f"❌ Upload failed for {file_path}: {e}")
            raise e
    else:
        return file_path

def get_line_count(text):
    if not text:
        return 2
    # 如果出现两个或以上"，"则返回3行
    if text.count("，") >= 2:
        return 3
    return 2


PROMPT_TEMPLATE = """
提示词生成一张竖版全屏商业宣传海报（9:16），整体风格为红色热血战报风格，强烈科技感与力量感，氛围震撼、专业、有规模感，具有明显纵深感与层次感，画面中部为视觉核心区域。

【背景】背景以红色为主色调，可使用深红、暗红、黑红形成层次过渡，画面允许出现红色能量光线、抽象网络矩阵结构、数据流、科技线条、发光粒子与动感光效，形成强烈速度感与冲击感，但不要出现任何人物、产品、UI界面、边框、贴纸、logo。

【主标题】在画面顶部区域放置主标题文字：{title}，分 {title_line} 行展示，每行字号基本一致，整体居中排布。主标题字体为红色渐变立体字，厚重有力量感，3D厚度明显，强视觉冲击力，带轻微发光效果，商业爆款主标题质感，边缘锐利干净。

【副标题/内容】在画面底部区域放置内容文字：{content}，分 {content_line} 行展示，整体居中排布。字体为白色中国风毛笔行书字体，笔触自然、有书写感，清晰易读，有东方韵味，与背景形成强烈对比。

【严格要求】画面中只允许出现以上两段文字（主标题 + 内容），不允许出现任何其他文字、数字、符号；不出现水印；整体构图干净、主次分明、视觉冲击力强，效果接近“红色科技战报爆款海报”。
"""

def generate_background(title, content, title_line, content_line):
    """
    Generates a background image using Banana API based on the title and content.
    """
    prompt = PROMPT_TEMPLATE.format(
        title=title, 
        content=content, 
        title_line=title_line, 
        content_line=content_line
    )
    
    print(f"🍌 Generating background for: {title}...")
    image_url = banana_client.generate_image(prompt, size="9:16")
    return image_url

def run_one(inputs: dict) -> dict:
    try:
        # Pre-process inputs for local files
        # NOTE: Keys passed here are what we prep internally. 
        # When calling SDK, they should match workflow.
        # However, our loop calls this function. 
        # Let's handle parameter remapping right before the API call to avoid confusion.
        
        # Checking for local file uploads (using our internal keys first)
        # Checking for local file uploads (using our internal keys first)
        if 'logo' in inputs:
            inputs['logo'] = upload_file_if_needed(inputs['logo'])
        if 'pic' in inputs:
            inputs['pic'] = upload_file_if_needed(inputs['pic'])

        if 'loge' in inputs: # Handle legacy/typo parameter name if passed early
             # NOTE: we are actively deprecating 'loge' in favor of 'logo'.
             # If caller passed 'loge', we upload it. But new logic uses 'logo'.
             inputs['loge'] = upload_file_if_needed(inputs['loge'])
            
        
        # New: backpic is passed as a URL, no upload needed.

        resp = coze.workflows.runs.create(
            workflow_id=workflow_id,
            parameters=inputs,
        )
        data = resp.model_dump() if hasattr(resp, "model_dump") else resp
        return data

    except Exception as e:
        print(f"❌ workflow failed for inputs: {inputs.get('title', 'Unknown')}")
        raise e

def find_key_in_result(result: dict, key_name: str) -> str:
    """
    通用查找逻辑：在常见路径下寻找指定 key_name (output 或 halfput)
    支持自动解析 JSON 字符串形式的 data
    """
    if isinstance(result, dict) and 'data' in result and isinstance(result['data'], str):
        try:
            parsed_data = json.loads(result['data'])
            if key_name in parsed_data:
                val = parsed_data[key_name]
                if isinstance(val, str) and val.startswith("http"):
                    return val
        except:
            pass

    for path in [
        (key_name,),
        ("data", key_name),
        ("data", "outputs", key_name),
        ("data", "result", key_name),
    ]:
        cur = result
        ok = True
        for k in path:
            if isinstance(cur, dict) and k in cur:
                cur = cur[k]
            else:
                ok = False
                break
        if ok and isinstance(cur, str) and cur.startswith("http"):
            return cur
    return None

def main():
    if not os.path.exists("batch.csv"):
        print("Error: 'batch.csv' not found. Please ensure the file exists.")
        return

    try:
        with open("batch.csv", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
    except UnicodeDecodeError:
         with open("batch.csv", newline="", encoding="gbk") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

    print(f"🚀 Starting batch for {len(rows)} rows...")

    for i, row in enumerate(rows, start=1):
        # Read from CSV (Standard names: title, content, logo, pic)
        inputs_raw = {
            "title": row["title"].strip(),
            "content": row["content"].strip(),
            "logo": row["logo"].strip(),
            "pic": row["pic"].strip(),
        }

        for attempt in range(1, 4):
            try:
                print(f"\nProcessing #{i}: {inputs_raw['title']} (Attempt {attempt})")

                # 1. Analyze text lines for Prompt
                title_line = get_line_count(inputs_raw['title'])
                content_line = get_line_count(inputs_raw['content'])

                # 2. Generate Background (Banana API)
                backpic_url = generate_background(inputs_raw['title'], inputs_raw['content'], title_line, content_line)
                
                if not backpic_url:
                    print(f"❌ Failed to generate background for #{i}. Skipping Coze generation.")
                    raise RuntimeError("Background generation failed")
                
                # 3. Prepare Coze Inputs with NEW Parameter Names
                # Parameters:
                # - content: Text (retained)
                # - logo: Logo image (CORRECTED from 'loge')
                # - pic: Main picture (retained)
                # - titile: Title text (was 'title') -- note typo 'titile' retained as possibly required by Workflow
                # - backpic: Background image URL (new)
                
                coze_inputs = {
                    "backpic": backpic_url,      # New Background
                    "pic": inputs_raw['pic'],    # Original Pic
                    "logo": inputs_raw['logo'],  # Logo -> 'logo'
                    "titile": inputs_raw['title'], # Title -> 'titile'
                    "content": inputs_raw['content'] # Content -> 'content'
                }

                # Call Coze
                result = run_one(coze_inputs)
                
                raw_image_url = find_key_in_result(result, "halfput")
                final_image_url = find_key_in_result(result, "output")

                if not raw_image_url and not final_image_url:
                    print(f"⚠️ Result structure: {result}")
                    raise RuntimeError("找不到任何图片URL (halfput/output)")

                # User requested simple naming: output1.png, output2.png
                
                # 1. 保存 halfput (原图) -> raw_outputs/output{i}_raw.png
                if raw_image_url:
                    filename_raw = f"output{i}_raw.png"
                    path_raw = os.path.join(RAW_DIR, filename_raw)
                    download(raw_image_url, path_raw)
                    print(f"✅ saved raw: {path_raw}")
                else:
                    print(f"⚠️ #{i} no halfput found")

                # 2. 保存 output (成品) -> outputs/output{i}.png
                if final_image_url:
                    filename_final = f"output{i}.png"
                    path_final = os.path.join(OUT_DIR, filename_final)
                    download(final_image_url, path_final)
                    print(f"✅ saved final: {path_final}")
                else:
                    print(f"⚠️ #{i} no output found")
                
                time.sleep(0.3)
                break 
            except Exception as e:
                print(f"⚠️ #{i} attempt {attempt} failed:", e)
                time.sleep(attempt * 2.0)
        else:
            print("❌ give up:", inputs_raw["title"])

if __name__ == "__main__":
    main()
API_BASE = "https://api.coze.cn/v1"


coze = Coze(auth=TokenAuth(token=coze_api_token), base_url=COZE_CN_BASE_URL)

# Initialize Banana Client
banana_api_key = config_manager.get_api_key()
# Ensure we have a key, if not try to load from config.json directly if needed or just rely on manager
if not banana_api_key:
    print("⚠️ Warning: Banana API Key not found in config. Please configure it in the GUI or config.json.")

banana_client = BananaClient(api_key=banana_api_key)


OUT_DIR = "outputs"
RAW_DIR = "raw_outputs" # 独立的文件夹存储 halfput
TEMP_DIR = "temp_images"

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)

headers = {
    "Authorization": f"Bearer {coze_api_token}",
}

def safe_name(s):
    """Sanitize filename for Windows"""
    # Replace invalid chars AND whitespace/newlines with underscore
    return re.sub(r'[\\/:*?"<>|\s]+', "_", s)[:80]

def download(url: str, path: str):
    try:
        r = requests.get(url, timeout=120, verify=False) # Disable SSL verify
        r.raise_for_status()
        with open(path, "wb") as f:
            f.write(r.content)
    except Exception as e:
        print(f"❌ Download failed for {path}: {e}")

def download_or_use_local(path_or_url):
    """
    If input is a URL, download it to a temp file.
    If input is a local file path, verify it exists.
    Returns: Local file path to be uploaded.
    """
    path_or_url = path_or_url.strip()
    
    if os.path.exists(path_or_url):
        return path_or_url
    
    if path_or_url.startswith("http"):
        h = hashlib.md5(path_or_url.encode()).hexdigest()
        ext = ".png"
        if ".jpg" in path_or_url: ext = ".jpg"
        if ".jpeg" in path_or_url: ext = ".jpeg"
        
        local_path = os.path.join(TEMP_DIR, f"{h}{ext}")
        
        if os.path.exists(local_path):
            print(f"  🔹 Using cached image: {local_path}")
            return local_path
            
        print(f"  ⬇️ Downloading resource: {path_or_url[:30]}...")
        try:
            r = requests.get(path_or_url, timeout=30, verify=False)
            r.raise_for_status()
            with open(local_path, "wb") as f:
                f.write(r.content)
            return local_path
        except Exception as e:
            raise RuntimeError(f"Download failed: {e}")
            
    raise FileNotFoundError(f"Input is neither a local file nor a reachable URL: {path_or_url}")

def upload_file_if_needed(file_path: str) -> dict:
    """
    Checks if the path is a local file. If so, uploads to Coze and returns file object.
    If it's a URL, returns it as is.
    """
    # Simple URL check
    if file_path.startswith("http://") or file_path.startswith("https://"):
        return file_path
    
    # It might be a local path string
    if os.path.exists(file_path):
        print(f"⬆️ Uploading local file: {file_path}")
        try:
            file_obj = coze.files.upload(file=open(file_path, "rb"))
            file_id = file_obj.id 
            print(f"✅ Uploaded. File ID: {file_id}")
            return {"type": "image", "file_id": file_id}
        except Exception as e:
            print(f"❌ Upload failed for {file_path}: {e}")
            raise e
    else:
        return file_path

def get_line_count(text):
    if not text:
        return 2
    # 如果出现两个或以上"，"则返回3行
    if text.count("，") >= 2:
        return 3
    return 2



PROMPT_TEMPLATE = """
提示词生成一张竖版全屏商业宣传海报（9:16），整体风格为红色热血战报风格，强烈科技感与力量感，氛围震撼、专业、有规模感，具有明显纵深感与层次感，画面中部为视觉核心区域。

【背景】背景以红色为主色调，可使用深红、暗红、黑红形成层次过渡，画面允许出现红色能量光线、抽象网络矩阵结构、数据流、科技线条、发光粒子与动感光效，形成强烈速度感与冲击感，但不要出现任何人物、产品、UI界面、边框、贴纸、logo。

【主标题】在画面顶部区域放置主标题文字：{title}，分 {title_line} 行展示，每行字号基本一致，整体居中排布。主标题字体为红色渐变立体字，厚重有力量感，3D厚度明显，强视觉冲击力，带轻微发光效果，商业爆款主标题质感，边缘锐利干净。

【副标题/内容】在画面底部区域放置内容文字：{content}，分 {content_line} 行展示，整体居中排布。字体为白色中国风毛笔行书字体，笔触自然、有书写感，清晰易读，有东方韵味，与背景形成强烈对比。

【严格要求】画面中只允许出现以上两段文字（主标题 + 内容），不允许出现任何其他文字、数字、符号；不出现水印；整体构图干净、主次分明、视觉冲击力强，效果接近“红色科技战报爆款海报”。
"""

def generate_background(title, content, title_line, content_line):
    """
    Generates a background image using Banana API based on the title and content.
    """
    prompt = PROMPT_TEMPLATE.format(
        title=title, 
        content=content, 
        title_line=title_line, 
        content_line=content_line
    )
    
    print(f"🍌 Generating background for: {title}...")
    image_url = banana_client.generate_image(prompt, size="9:16")
    return image_url

def run_one(inputs: dict) -> dict:
    try:
        # Pre-process inputs for local files
        if 'logo' in inputs:
            inputs['logo'] = upload_file_if_needed(inputs['logo'])
        if 'pic' in inputs:
            inputs['pic'] = upload_file_if_needed(inputs['pic'])
        # backpic is strictly a URL from Banana API, no upload needed usually, 
        # but if we wanted to support local files we could add it. 
        # For now, it's just a URL string passed to Coze.

        # Remove auto-calculate line counts from here, as they are not needed by Coze anymore 
        # (Coze just pastes the image), OR if Coze still needs them we keep them.
        # But per requirements: "Python 脚本将这张 backpic ... 传给 Coze ... Coze 仅负责将 Logo 和 Pic 贴在 backpic 上"
        # So Coze likely doesn't need title/content anymore.
        # We will clean up inputs to only send what Coze needs if requested, 
        # but safely sending extra params usually doesn't hurt.
        # However, we MUST add backpic.


        resp = coze.workflows.runs.create(
            workflow_id=workflow_id,
            parameters=inputs,
        )
        data = resp.model_dump() if hasattr(resp, "model_dump") else resp
        return data

    except Exception as e:
        print(f"❌ workflow failed for inputs: {inputs.get('title', 'Unknown')}")
        raise e

def find_key_in_result(result: dict, key_name: str) -> str:
    """
    通用查找逻辑：在常见路径下寻找指定 key_name (output 或 halfput)
    支持自动解析 JSON 字符串形式的 data
    """
    if isinstance(result, dict) and 'data' in result and isinstance(result['data'], str):
        try:
            parsed_data = json.loads(result['data'])
            if key_name in parsed_data:
                val = parsed_data[key_name]
                if isinstance(val, str) and val.startswith("http"):
                    return val
        except:
            pass

    for path in [
        (key_name,),
        ("data", key_name),
        ("data", "outputs", key_name),
        ("data", "result", key_name),
    ]:
        cur = result
        ok = True
        for k in path:
            if isinstance(cur, dict) and k in cur:
                cur = cur[k]
            else:
                ok = False
                break
        if ok and isinstance(cur, str) and cur.startswith("http"):
            return cur
    return None

def main():
    if not os.path.exists("batch.csv"):
        print("Error: 'batch.csv' not found. Please ensure the file exists.")
        return

    try:
        with open("batch.csv", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
    except UnicodeDecodeError:
         with open("batch.csv", newline="", encoding="gbk") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

    print(f"🚀 Starting batch for {len(rows)} rows...")

    for i, row in enumerate(rows, start=1):
        inputs = {
            "title": row["title"].strip(),
            "content": row["content"].strip(),
            "logo": row["logo"].strip(),
            "pic": row["pic"].strip(),
        }

        for attempt in range(1, 4):
            try:
                print(f"\nProcessing #{i}: {inputs['title']} (Attempt {attempt})")

                # 1. Analyze text lines for Prompt
                title_line = get_line_count(inputs['title'])
                content_line = get_line_count(inputs['content'])

                # 2. Generate Background (Banana API)
                backpic_url = generate_background(inputs['title'], inputs['content'], title_line, content_line)
                
                if not backpic_url:
                    print(f"❌ Failed to generate background for #{i}. Skipping Coze generation.")
                    raise RuntimeError("Background generation failed")

                # 3. Prepare Coze Inputs
                # New Coze Workflow expects: backpic, pic, logo
                coze_inputs = {
                    "backpic": backpic_url,
                    "pic": inputs['pic'],
                    "logo": inputs['logo']
                }

                # Call Coze
                result = run_one(coze_inputs)

                
                raw_image_url = find_key_in_result(result, "halfput")
                final_image_url = find_key_in_result(result, "output")

                if not raw_image_url and not final_image_url:
                    print(f"⚠️ Result structure: {result}")
                    raise RuntimeError("找不到任何图片URL (halfput/output)")

                # User requested simple naming: output1.png, output2.png
                
                # 1. 保存 halfput (原图) -> raw_outputs/output{i}_raw.png
                if raw_image_url:
                    filename_raw = f"output{i}_raw.png"
                    path_raw = os.path.join(RAW_DIR, filename_raw)
                    download(raw_image_url, path_raw)
                    print(f"✅ saved raw: {path_raw}")
                else:
                    print(f"⚠️ #{i} no halfput found")

                # 2. 保存 output (成品) -> outputs/output{i}.png
                if final_image_url:
                    filename_final = f"output{i}.png"
                    path_final = os.path.join(OUT_DIR, filename_final)
                    download(final_image_url, path_final)
                    print(f"✅ saved final: {path_final}")
                else:
                    print(f"⚠️ #{i} no output found")
                
                time.sleep(0.3)
                break 
            except Exception as e:
                print(f"⚠️ #{i} attempt {attempt} failed:", e)
                time.sleep(attempt * 2.0)
        else:
            print("❌ give up:", inputs["title"])

if __name__ == "__main__":
    main()
