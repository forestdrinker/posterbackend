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

# Disable insecure request warnings for proxy bypassing
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# --- Configuration ---
coze_api_token = 'pat_mEKhM108dfitAlqUnYl1eAKPExtT2SO8sRSNp5ZUWlgnUasNVACMOH5JjSY6JG7a'
workflow_id = "7598481468436480052"
API_BASE = "https://api.coze.cn/v1"

coze = Coze(auth=TokenAuth(token=coze_api_token), base_url=COZE_CN_BASE_URL)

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

def run_one(inputs: dict) -> dict:
    try:
        # Pre-process inputs for local files
        if 'logo' in inputs:
            inputs['logo'] = upload_file_if_needed(inputs['logo'])
        if 'pic' in inputs:
            inputs['pic'] = upload_file_if_needed(inputs['pic'])

        # Auto-calculate line counts
        inputs['title_line'] = get_line_count(inputs.get('title', ''))
        inputs['content_line'] = get_line_count(inputs.get('content', ''))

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
                result = run_one(inputs)
                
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
