import csv
import os

def find_file(filename, search_dirs):
    for d in search_dirs:
        path = os.path.join(d, filename)
        if os.path.exists(path):
            return path
    return None

def fix_paths():
    if not os.path.exists("batch.csv"):
        print("batch.csv not found")
        return

    # Try reading with different encodings
    rows = []
    fieldnames = []
    encoding = 'utf-8-sig'
    
    try:
        with open("batch.csv", 'r', encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            rows = list(reader)
    except:
        encoding = 'gbk'
        with open("batch.csv", 'r', encoding='gbk', newline='') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            rows = list(reader)

    print(f"Read {len(rows)} rows with encoding {encoding}")

    updated_count = 0
    search_dirs = ['.', 'raw_images', 'temp_images']
    
    # We might have absolute paths like "C:\Users\...\raw_images\img.png"
    # We want to convert to "raw_images\img.png" OR just find where the file is now.

    for i, row in enumerate(rows):
        changed = False
        for col in ['logo', 'pic']:
            val = row.get(col, '').strip()
            if not val: continue
            if val.startswith(('http://', 'https://')): continue

            # Check if it exists as is
            if os.path.exists(val):
                # If it's absolute, make it relative if possible
                if os.path.isabs(val):
                    try:
                        rel = os.path.relpath(val, '.')
                        if not rel.startswith('..'):
                            row[col] = rel
                            changed = True
                            continue
                    except ValueError:
                        pass
            
            # If not exists or we want to force relative lookup by basename
            basename = os.path.basename(val)
            # Try to find it in likely folders
            found_path = find_file(basename, search_dirs)
            
            if found_path:
                if found_path != val:
                    # Normalize separators
                    found_path = found_path.replace('/', '\\')
                    row[col] = found_path
                    changed = True
            else:
                # If not found, verify if maybe the original path was pointing to a standard folder structure
                # e.g. .../raw_images/foo.png -> raw_images/foo.png
                # This helps if the file is missing but we want the path to be correct conceptually
                if 'raw_images' in val:
                    new_val = os.path.join('raw_images', basename)
                    if new_val != val:
                        row[col] = new_val
                        changed = True
                elif 'temp_images' in val:
                    new_val = os.path.join('temp_images', basename)
                    if new_val != val:
                        row[col] = new_val
                        changed = True
        
        if changed:
            updated_count += 1

    with open("batch.csv", 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Updated {updated_count} rows in batch.csv")

if __name__ == "__main__":
    fix_paths()
