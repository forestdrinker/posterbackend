import csv
import re
import shutil
import os

INPUT_FILE = "batch.csv"
BACKUP_FILE = "batch_backup.csv"

def clean_text(text):
    if not text:
        return text
    # Remove leading numbers followed by dot, comma, pause mark, or space
    # e.g., "1. Hello", "2、你好", "3 Hello", "4.紧跟"
    # Regex: Start of line, digits, optional dot/comma/顿号, optional whitespace
    new_text = re.sub(r'^\d+[.,、\s]\s*', '', text)
    return new_text

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ {INPUT_FILE} not found.")
        return

    # Backup
    shutil.copy(INPUT_FILE, BACKUP_FILE)
    print(f"✅ Backed up to {BACKUP_FILE}")

    rows = []
    encoding_used = 'utf-8-sig'
    
    # Read
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            rows = list(reader)
    except UnicodeDecodeError:
        encoding_used = 'gbk'
        with open(INPUT_FILE, 'r', encoding='gbk') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            rows = list(reader)
    
    print(f"📖 Read {len(rows)} rows using {encoding_used}")

    # Process
    cleaned_count = 0
    for row in rows:
        orig_title = row.get('title', '')
        orig_content = row.get('content', '')
        
        new_title = clean_text(orig_title)
        new_content = clean_text(orig_content)
        
        if new_title != orig_title or new_content != orig_content:
            cleaned_count += 1
            row['title'] = new_title
            row['content'] = new_content
            # Debug print for first few
            if cleaned_count <= 3:
                print(f"  🔹 Cleaned: '{orig_content}' -> '{new_content}'")

    # Write back (Always UTF-8-SIG for Excel compatibility)
    with open(INPUT_FILE, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    
    print(f"✅ Updated {INPUT_FILE}. Cleaned {cleaned_count} rows.")

if __name__ == "__main__":
    main()
