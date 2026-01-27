
import sys
from modules.database import Database
from modules.utils import setup_logger

logger = setup_logger('verify_data')

def verify():
    try:
        db = Database()
        print("\n" + "="*50)
        print("正在从数据库读取记录...")
        print("="*50)
        
        with db.get_connection() as conn:
            with conn.cursor() as cursor:
                # 查询所有记录
                cursor.execute("SELECT * FROM wjx_audit_records_v2")
                records = cursor.fetchall()
                
                if not records:
                    print("⚠️  表中没有记录 (0 条)")
                    return

                print(f"✅  共发现 {len(records)} 条记录:\n")
                
                for r in records:
                    print(f"ID: {r['id']}")
                    print(f"  - 答卷ID (answer_id): {r['answer_id']}")
                    print(f"  - 姓名 (name): {r['name']}")
                    print(f"  - Title: {r['title']}")
                    print(f"  - 半身照: {r['half_body_photo_path']}")
                    print(f"  - 全身照: {r['full_body_photo_path']}")
                    print(f"  - 原始媒体: {r['original_media_path']}")
                    print(f"  - MP3路径: {r['mp3_path']}")
                    print(f"  - 审核状态: {r['audit_status']}")
                    print("-" * 30)
                    
    except Exception as e:
        print(f"❌ 读取失败: {e}")

if __name__ == "__main__":
    verify()
