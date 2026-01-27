import csv
import os
import time
from batch_run import run_one, find_key_in_result, download, OUT_DIR, RAW_DIR, upload_file_if_needed

def test_single_row():
    print("🚀 Starting Final Verification (1 Row Only)...")
    
    if not os.path.exists("batch.csv"):
        print("❌ Error: batch.csv not found")
        return

    # Read only the first row
    first_row = None
    with open("batch.csv", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        try:
            first_row = next(reader)
        except StopIteration:
            print("❌ Error: batch.csv is empty")
            return

    print(f"📋 Test Content: {first_row['title']}")

    inputs = {
        "title": first_row["title"].strip(),
        "content": first_row["content"].strip(),
        "logo": first_row["logo"].strip(),
        "pic": first_row["pic"].strip(),
    }

    try:
        # 1. Run Workflow
        print("⏳ Calling Workflow...")
        result = run_one(inputs)
        print("✅ Workflow Returned!")
        
        # 2. Parse Results
        raw_image_url = find_key_in_result(result, "halfput")
        final_image_url = find_key_in_result(result, "output")

        if not raw_image_url and not final_image_url:
            print(f"❌ FAILED to find any images. Dumping result:")
            print(result)
            return

        # 3. Save with NEW Naming Scheme (output1)
        i = 1
        
        if raw_image_url:
            filename_raw = f"output{i}_raw.png"
            path = os.path.join(RAW_DIR, filename_raw)
            download(raw_image_url, path)
            if os.path.exists(path):
                print(f"🎉 SUCCEEDED Saving Raw: {path} (Size: {os.path.getsize(path)} bytes)")
            else:
                print(f"❌ FAILED to save Raw: {path}")

        if final_image_url:
            filename_final = f"output{i}.png"
            path = os.path.join(OUT_DIR, filename_final)
            download(final_image_url, path)
            if os.path.exists(path):
                print(f"🎉 SUCCEEDED Saving Final: {path} (Size: {os.path.getsize(path)} bytes)")
            else:
                print(f"❌ FAILED to save Final: {path}")

    except Exception as e:
        print(f"❌ CRITICAL ERROR: {e}")

if __name__ == "__main__":
    test_single_row()
