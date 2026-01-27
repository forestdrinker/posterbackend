import os
import requests
from cozepy import COZE_CN_BASE_URL, Coze, TokenAuth

# --- Config ---
coze_api_token = 'pat_mEKhM108dfitAlqUnYl1eAKPExtT2SO8sRSNp5ZUWlgnUasNVACMOH5JjSY6JG7a'
workflow_id = "7598481468436480052"

coze = Coze(auth=TokenAuth(token=coze_api_token), base_url=COZE_CN_BASE_URL)

def debug_run():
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
        # Initial strings from CSV
        "logo": row["logo"].strip(),
        "pic": row["pic"].strip(),
    }
    
    # Auto-calculate line counts
    def get_len(t):
        if not t: return 2
        return 3 if len(t) > 20 else 2
        
    inputs['title_line'] = get_len(inputs.get('title', ''))
    inputs['content_line'] = get_len(inputs.get('content', ''))
    
    # Upload Logic
    for key in ['logo', 'pic']:
        path = inputs[key]
        if os.path.exists(path):
            print(f"🚀 Uploading {key}: {path} ...")
            try:
                # Use requests to upload to be sure we get a valid ID
                # Actually stick to SDK if it worked
                file_obj = coze.files.upload(file=open(path, "rb"))
                print(f"✅ Upload success. ID: {file_obj.id}")
                
                # INSPECTION
                try:
                     print(f"🧐 File Obj Dir: {dir(file_obj)}")
                     # Try to see if there is a 'url' or 'download_url'
                     if hasattr(file_obj, 'url'):
                         print(f"🎯 Found URL: {file_obj.url}")
                         inputs[key] = file_obj.url
                     elif hasattr(file_obj, 'download_url'):
                         print(f"🎯 Found Download URL: {file_obj.download_url}")
                         inputs[key] = file_obj.download_url
                     else:
                         # Fallback: Try wrapping ID if string failed previously
                         # But let's just stick to ID for this run to see inspection output
                         # Or try the wrapper format
                         print("⚠️ No URL found, checking if wrapping works...")
                         # inputs[key] = file_obj.id
                         # TRY WRAPPER
                         inputs[key] = {"type": "image", "file_id": file_obj.id}
                         print(f"⚠️ Trying wrapper format: {inputs[key]}")
                except Exception as ex:
                    print(f"Inspection error: {ex}")
                    inputs[key] = file_obj.id

            except Exception as e:
                print(f"❌ Upload failed: {e}")
                return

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
        
        # Parse response
        try:
            resp_json = resp.json()
            print(f"🔍 Response JSON Keys: {list(resp_json.keys())}")
            if 'data' in resp_json:
                data_val = resp_json['data']
                print(f"🔍 Class of 'data': {type(data_val)}")
                print(f"🔍 Content of 'data': {data_val}")
                
                # Check if it needs secondary parsing
                if isinstance(data_val, str):
                    import json
                    try:
                        parsed_data = json.loads(data_val)
                        print(f"🔍 Parsed 'data' Keys: {list(parsed_data.keys())}")
                    except:
                        print("⚠️ 'data' is string but not valid JSON")
        except Exception as e:
            print(f"⚠️ Failed to parse response as JSON: {e}")
            
        # Print body in chunks to avoid truncation
        body = resp.text
        print("⬅️ Response Body Start:")
        print(body[:500])
        print("⬅️ Response Body End")
        
    except Exception as e:
        print(f"❌ Network/Request failed: {e}")

if __name__ == "__main__":
    debug_run()
