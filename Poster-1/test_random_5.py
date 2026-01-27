import csv
import os
import random
import time
from batch_run import run_one, find_key_in_result, download, OUT_DIR, RAW_DIR

def main():
    print("🚀 Starting Random 5 Verification...")
    
    if not os.path.exists("batch.csv"):
        print("❌ Error: batch.csv not found")
        return

    # Read all rows
    rows = []
    try:
        with open("batch.csv", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
    except UnicodeDecodeError:
         with open("batch.csv", newline="", encoding="gbk") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

    if not rows:
        print("❌ Error: batch.csv is empty")
        return

    # Pick 5 random
    sample_size = min(5, len(rows))
    selected_rows = random.sample(rows, sample_size)
    print(f"🎲 Selected {sample_size} random rows.")

    # Determine start index based on existing files
    existing_files = [f for f in os.listdir(OUT_DIR) if f.startswith("random") and f.endswith(".png")]
    max_idx = 0
    for f in existing_files:
        try:
            # extract number from randomX.png
            num_part = f.replace("random", "").replace(".png", "")
            if num_part.isdigit():
                idx = int(num_part)
                if idx > max_idx:
                    max_idx = idx
        except ValueError:
            pass

    start_index = max_idx + 1
    print(f"⏩ Starting numbering from {start_index}")

    for i, row in enumerate(selected_rows, start=start_index):
        print(f"\nProcessing Random #{i}: {row['title']}")
        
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

            if not raw_image_url and not final_image_url:
                print(f"⚠️ Failed to get URLs for {row['title']}")
                continue

            # Save with 'random' prefix
            if raw_image_url:
                filename = f"random{i}_raw.png"
                path = os.path.join(RAW_DIR, filename)
                download(raw_image_url, path)
                print(f"✅ Saved Raw: {path}")

            if final_image_url:
                filename = f"random{i}.png"
                path = os.path.join(OUT_DIR, filename)
                download(final_image_url, path)
                print(f"✅ Saved Final: {path}")

            time.sleep(1)

        except Exception as e:
            print(f"❌ Error processing {row['title']}: {e}")

if __name__ == "__main__":
    main()
