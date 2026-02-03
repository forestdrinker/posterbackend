import csv
import os
import time
import requests
import json
import re
import hashlib
import urllib3
from cozepy import COZE_CN_BASE_URL, Coze, TokenAuth
from app.config import settings
from app.services.nanobanana_api import NanoBananaAPI

# Disable insecure request warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Initialize Clients from Settings
coze = Coze(auth=TokenAuth(token=settings.COZE_API_TOKEN), base_url=COZE_CN_BASE_URL)
banana_client = NanoBananaAPI(api_key=settings.BANANA_API_KEY, host=settings.BANANA_HOST)

OUT_DIR = "../uploads/outputs"
RAW_DIR = "raw_outputs"
TEMP_DIR = "temp_images"

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(TEMP_DIR, exist_ok=True)

PROMPT_TEMPLATE = """
提示词生成一张竖版全屏商业宣传海报（9:16），整体风格为红色热血战报风格，强烈科技感与力量感，氛围震撼、专业、有规模感，具有明显纵深感与层次感，画面中部为视觉核心区域�?

【背景】背景以红色为主色调，可使用深红、暗红、黑红形成层次过渡，画面允许出现红色能量光线、抽象网络矩阵结构、数据流、科技线条、发光粒子与动感光效，形成强烈速度感与冲击感，但不要出现任何人物、产品、UI界面、边框、贴纸、logo�?

【主标题】在画面顶部区域放置主标题文字：{title}，分 {title_line} 行展示，每行字号基本一致，整体居中排布。主标题字体为红色渐变立体字，厚重有力量感，3D厚度明显，强视觉冲击力，带轻微发光效果，商业爆款主标题质感，边缘锐利干净�?

【副标题/内容】在画面底部区域放置内容文字：{content}，分 {content_line} 行展示，整体居中排布。字体为白色中国风毛笔行书字体，笔触自然、有书写感，清晰易读，有东方韵味，与背景形成强烈对比�?

【严格要求】画面中只允许出现以上两段文字（主标�?+ 内容），不允许出现任何其他文字、数字、符号；不出现水印；整体构图干净、主次分明、视觉冲击力强，效果接近“红色科技战报爆款海报”�?
"""

def safe_name(s):
    return re.sub(r'[\\/:*?"<>|\s]+', "_", s)[:80]

def download(url: str, path: str):
    try:
        r = requests.get(url, timeout=120, verify=False)
        r.raise_for_status()
        with open(path, "wb") as f:
            f.write(r.content)
    except Exception as e:
        print(f"�?Download failed for {path}: {e}")

def upload_file_if_needed(file_path: str) -> dict:
    if file_path.startswith("http://") or file_path.startswith("https://"):
        return file_path
    if os.path.exists(file_path):
        print(f"⬆️ Uploading local file: {file_path}")
        try:
            file_obj = coze.files.upload(file=open(file_path, "rb"))
            return {"type": "image", "file_id": file_obj.id}
        except Exception as e:
            print(f"�?Upload failed for {file_path}: {e}")
            raise e
    return file_path

def get_line_count(text):
    if not text: return 2
    if text.count("�?) >= 2: return 3
    return 2

def generate_background(title, content, title_line, content_line):
    prompt = PROMPT_TEMPLATE.format(
        title=title, 
        content=content, 
        title_line=title_line, 
        content_line=content_line
    )
    print(f"🍌 Generating background for: {title}...")
    result = banana_client.draw(
        prompt=prompt,
        model=settings.BANANA_DEFAULT_MODEL,
        aspect_ratio="9:16",
        image_size=settings.BANANA_DEFAULT_IMAGE_SIZE,
        use_stream=True
    )
    if result.get("status") == "succeeded" and result.get("results"):
        return result["results"][0].get("url")
    return None

def run_one(inputs: dict) -> dict:
    if 'logo' in inputs:
        inputs['logo'] = upload_file_if_needed(inputs['logo'])
    if 'pic' in inputs:
        inputs['pic'] = upload_file_if_needed(inputs['pic'])

    resp = coze.workflows.runs.create(
        workflow_id=settings.COZE_WORKFLOW_ID,
        parameters=inputs,
    )
    return resp.model_dump() if hasattr(resp, "model_dump") else resp

def find_key_in_result(result: dict, key_name: str) -> str:
    if isinstance(result, dict) and 'data' in result and isinstance(result['data'], str):
        try:
            parsed_data = json.loads(result['data'])
            if key_name in parsed_data:
                val = parsed_data[key_name]
                if isinstance(val, str) and val.startswith("http"):
                    return val
        except:
            pass

    for path in [(key_name,), ("data", key_name), ("data", "outputs", key_name), ("data", "result", key_name)]:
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
        print("Error: 'batch.csv' not found.")
        return

    try:
        with open("batch.csv", newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    except UnicodeDecodeError:
        with open("batch.csv", newline="", encoding="gbk") as f:
            rows = list(csv.DictReader(f))

    print(f"🚀 Starting batch for {len(rows)} rows...")

    for i, row in enumerate(rows, start=1):
        inputs_raw = {
            "title": row.get("title", "").strip(),
            "content": row.get("content", "").strip(),
            "logo": row.get("logo", "").strip(),
            "pic": row.get("pic", "").strip(),
        }

        for attempt in range(1, 4):
            try:
                print(f"\nProcessing #{i}: {inputs_raw['title']} (Attempt {attempt})")
                title_line = get_line_count(inputs_raw['title'])
                content_line = get_line_count(inputs_raw['content'])
                backpic_url = generate_background(inputs_raw['title'], inputs_raw['content'], title_line, content_line)
                
                if not backpic_url: raise RuntimeError("Background generation failed")
                
                coze_inputs = {
                    "backpic": backpic_url,
                    "pic": inputs_raw['pic'],
                    "logo": inputs_raw['logo'],
                    "titile": inputs_raw['title'], # Workflow might expect 'titile'
                    "content": inputs_raw['content']
                }

                result = run_one(coze_inputs)
                raw_image_url = find_key_in_result(result, "halfput")
                final_image_url = find_key_in_result(result, "output")

                if raw_image_url:
                    download(raw_image_url, os.path.join(RAW_DIR, f"output{i}_raw.png"))
                if final_image_url:
                    download(final_image_url, os.path.join(OUT_DIR, f"output{i}.png"))
                
                break 
            except Exception as e:
                print(f"⚠️ #{i} attempt {attempt} failed:", e)
                time.sleep(attempt * 2.0)

if __name__ == "__main__":
    main()
