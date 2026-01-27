
import csv
import random
import os

def main():
    source_file = "batch_real.csv"
    target_file = "batch.csv"

    if not os.path.exists(source_file):
        print(f"❌ Source file {source_file} not found!")
        return

    try:
        with open(source_file, newline="", encoding="utf-8-sig") as f:
            lines = list(csv.reader(f))
    except UnicodeDecodeError:
        with open(source_file, newline="", encoding="gbk") as f:
            lines = list(csv.reader(f))

    if len(lines) < 2:
        print("❌ Not enough data in source file.")
        return

    header = lines[0]
    data_rows = lines[1:]

    # Select 5 random rows (or all if less than 5)
    sample_size = min(5, len(data_rows))
    selected_rows = random.sample(data_rows, sample_size)

    print(f"✅ Selected {len(selected_rows)} random rows from {len(data_rows)} total.")

    with open(target_file, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(selected_rows)
    
    print(f"✅ Saved to {target_file}. Ready to run batch_run.py.")

if __name__ == "__main__":
    main()
