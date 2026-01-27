import os
import csv
import glob

# ================= CONFIGURATION =================
# 把这里改成你存放图片的文件夹名字
SOURCE_DIR = "raw_images" 
# 默认的 Logo 路径 (当前目录下的 logo.png)
DEFAULT_LOGO = os.path.abspath("logo.png")
# 生成的 CSV 文件名
OUTPUT_CSV = "batch.csv"
# =================================================

def scan_and_generate():
    # 1. Check/Create source directory
    if not os.path.exists(SOURCE_DIR):
        os.makedirs(SOURCE_DIR)
        print(f"📁 已为您创建文件夹: {os.path.abspath(SOURCE_DIR)}")
        print(f"👉 请把所有需要制作海报的【图片】都丢进去，然后再次运行这个脚本！")
        return

    # 2. Scan images
    print(f"🔎 正在扫描 '{SOURCE_DIR}' 文件夹...")
    image_files = []
    # Support common formats
    for ext in ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.JPG', '*.PNG']:
        image_files.extend(glob.glob(os.path.join(SOURCE_DIR, ext)))
    
    if not image_files:
        print(f"⚠️  '{SOURCE_DIR}' 文件夹是空的。请放入图片后再试。")
        return

    print(f"✅ 发现了 {len(image_files)} 张图片。")

    # 3. Check Logo
    logo_path = DEFAULT_LOGO
    if not os.path.exists(logo_path):
        print(f"⚠️  注意：当前目录下没找到 logo.png，CSV 里将使用空路径，后续请手动补充。")
        logo_path = ""

    # 4. Prepare Data
    rows = []
    for img_path in image_files:
        abs_path = os.path.abspath(img_path)
        filename = os.path.basename(img_path)
        row = {
            "title": "惊喜大奖",
            "content": "激烈竞争中强势突围\n荣获本次活动大奖\n用结果证明真正实力",
            "logo": logo_path,
            "pic": abs_path
        }
        rows.append(row)

    # 5. Write CSV (Using GBK for Excel compatibility on Windows)
    try:
        with open(OUTPUT_CSV, 'w', newline='', encoding='gbk') as f:
            writer = csv.DictWriter(f, fieldnames=["title", "content", "logo", "pic"])
            writer.writeheader()
            writer.writerows(rows)
        
        print(f"\n🎉 成功生成 '{OUTPUT_CSV}'！")
        print(f"📝 包含 {len(rows)} 条任务。")
        print(f"👉 接下来：")
        print(f"  1. 用 Excel 打开 '{OUTPUT_CSV}' 修改文案。")
        print(f"  2. 运行 'python batch_run.py' 开始批量生产。")
        
    except Exception as e:
        print(f"❌ 写入 CSV 失败: {e}")
        print("💡 提示：请检查 'batch.csv' 是否被 Excel 占用，请先关闭它！")

if __name__ == "__main__":
    scan_and_generate()
