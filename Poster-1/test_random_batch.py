import csv
import os
import time
import requests
import random
from cozepy import COZE_CN_BASE_URL, Coze, TokenAuth

# --- Reusing Configuration ---
coze_api_token = 'pat_mEKhM108dfitAlqUnYl1eAKPExtT2SO8sRSNp5ZUWlgnUasNVACMOH5JjSY6JG7a'
workflow_id = "7598481468436480052"

coze = Coze(auth=TokenAuth(token=coze_api_token), base_url=COZE_CN_BASE_URL)

OUT_DIR = "outputs"
RAW_DIR = "raw_outputs" 

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RAW_DIR, exist_ok=True)

def download(url: str, path: str):
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    with open(path, "wb") as f:
        f.write(r.content)

def upload_file_if_needed(file_path: str) -> str:
    """
    Checks if the path is a local file. If so, uploads to Coze and returns file_id.
    If it's a URL, returns it as is.
    """
    if file_path.startswith("http://") or file_path.startswith("https://"):
        return file_path
    
    if os.path.exists(file_path):
        print(f"⬆️ Uploading local file: {file_path}")
        try:
            # Assumes coze.files.upload method exists and returns a File object with 'id'
            file_obj = coze.files.upload(file=open(file_path, "rb"))
            # According to typical Coze SDK usage
            file_id = file_obj.id 
            print(f"✅ Uploaded. File ID: {file_id}")
            # Fix: Wrap in dictionary for Workflow API
            return {"type": "image", "file_id": file_id}
        except Exception as e:
            print(f"❌ Upload failed for {file_path}: {e}")
            raise e
    else:
        print(f"⚠️ Warning: File not found locally and not a URL: {file_path}")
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
        
        print(f"DEBUG: Calling workflow with inputs: {inputs}")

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
        print("Error: 'batch.csv' not found.")
        return

    # Read all rows
    all_rows = []
    with open("batch.csv", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        all_rows = list(reader)
    
    if not all_rows:
        print("Batch file is empty.")
        return

    # Randomly select 1 row for quick testing
    sample_size = min(1, len(all_rows))
    selected_rows = random.sample(all_rows, sample_size)
    
    print(f"🎲 Selected {sample_size} random rows for testing:\n")

    for i, row in enumerate(selected_rows, start=1):
        print(f"--- Test Case #{i}: {row['title']} ---")
        
        inputs = {
            "title": row["title"].strip(),
            "content": row["content"].strip(),
            "logo": row["logo"].strip(),
            "pic": row["pic"].strip(),
        }

        try:
            result = run_one(inputs)
            
            raw_image_url = find_key_in_result(result, "halfput")
            final_image_url = find_key_in_result(result, "output")

            safe_title = inputs['title']
            for char in '<>:"/\\|?*':
                safe_title = safe_title.replace(char, '_')
            
            # Use 'test_' prefix to differ form production files
            # 1. Save halfput
            if raw_image_url:
                filename_raw = f"test_{i:02d}_{safe_title}_raw.png"
                path_raw = os.path.join(RAW_DIR, filename_raw)
                download(raw_image_url, path_raw)
                print(f"✅ saved raw: {path_raw}")
            else:
                print(f"⚠️ no halfput found")

            # 2. Save output
            if final_image_url:
                filename_final = f"test_{i:02d}_{safe_title}.png"
                path_final = os.path.join(OUT_DIR, filename_final)
                download(final_image_url, path_final)
                print(f"✅ saved final: {path_final}")
            else:
                print(f"⚠️ no output found")
            
        except Exception as e:
            print(f"❌ Failed: {e}")
        
        print("")
        time.sleep(1)

if __name__ == "__main__":
    main()
