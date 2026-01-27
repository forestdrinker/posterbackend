import os
import requests
from cozepy import COZE_CN_BASE_URL, Coze, TokenAuth

# --- Config ---
coze_api_token = 'pat_mEKhM108dfitAlqUnYl1eAKPExtT2SO8sRSNp5ZUWlgnUasNVACMOH5JjSY6JG7a'
workflow_id = "7598481468436480052"

coze = Coze(auth=TokenAuth(token=coze_api_token), base_url=COZE_CN_BASE_URL)

def debug_run():
    # 1. Mock Data - Ensure these files exist or use a dummy file
    # We will pick the FIRST row from batch.csv to be safe, or just use a known file if found.
    import csv
    if not os.path.exists("batch.csv"):
        print("No batch.csv found.")
        return
        
    row = {}
    with open("batch.csv", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        row = next(reader)
    
    print(f"🧐 Debugging with row 1: {row['title']}")
    
    inputs = {
        "title": row["title"].strip(),
        "content": row["content"].strip(),
        "logo": row["logo"].strip(),
        "pic": row["pic"].strip(),
    }
    
    # 2. Upload Logic Verbose
    for key in ['logo', 'pic']:
        path = inputs[key]
        if os.path.exists(path):
            print(f"🚀 Uploading {key}: {path} ...")
            try:
                # Use requests directly if SDK is opaque, but let's try SDK first with print
                file_obj = coze.files.upload(file=open(path, "rb"))
                print(f"✅ Upload success! Result Type: {type(file_obj)}")
                print(f"✅ File ID: {file_obj.id}")
                # inputs[key] = file_obj.id 
                # HYPOTHESIS: Try passing JSON object if ID alone fails? 
                # But let's stick to ID first and see the error message.
                inputs[key] = file_obj.id
            except Exception as e:
                print(f"❌ Upload failed: {e}")
                return
        else:
            print(f"⚠️ File not found locally: {path}, using as string.")

    print(f"📦 Final Inputs passed to API: {inputs}")

    # 3. Call Workflow (Requests fallback to see RAW response)
    # The SDK hides the raw response body in the exception sometimes. 
    # Let's use requests directly to be 1000% sure we see the error msg.
    
    url = f"{COZE_CN_BASE_URL}/v1/workflow/run"
    headers = {
        "Authorization": f"Bearer {coze_api_token}",
        "Content-Type": "application/json"
    }
    payload = {
        "workflow_id": workflow_id,
        "parameters": inputs
    }
    
    print(f"📡 Sending POST to {url}...")
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=60)
        print(f"⬅️ Response Status: {resp.status_code}")
        print(f"⬅️ Response Body: {resp.text}") 
        
        # Also try to parse if 200
        if resp.status_code == 200:
            print("🎉 Success??")
    except Exception as e:
        print(f"❌ Network/Request failed: {e}")

if __name__ == "__main__":
    debug_run()
