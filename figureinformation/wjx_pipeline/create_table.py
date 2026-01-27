"""
创建数据库表脚本
"""
import pymysql
from modules.utils import Config

def create_table():
    config = Config()
    
    # SQL 建表语句
    create_sql = """
    CREATE TABLE IF NOT EXISTS `wjx_audit_records_v2` (
      `id` INT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',

      `survey_id` VARCHAR(100) NOT NULL COMMENT '问卷ID',
      `answer_id` VARCHAR(100) NOT NULL COMMENT '答卷ID（业务唯一标识）',

      `half_body_photo_path` VARCHAR(500) DEFAULT NULL COMMENT '半身照路径',
      `full_body_photo_path` VARCHAR(500) DEFAULT NULL COMMENT '全身照路径',

      `original_media_path` VARCHAR(500) DEFAULT NULL COMMENT '原始音视频路径',
      `mp3_path` VARCHAR(500) DEFAULT NULL COMMENT '转换后MP3路径',

      `name` VARCHAR(100) DEFAULT NULL COMMENT '姓名',
      `title` VARCHAR(8) DEFAULT NULL COMMENT '标题（≤8字）',

      `audit_status` VARCHAR(20) DEFAULT '待审核' COMMENT '审核状态',
      `audit_remark` TEXT DEFAULT NULL COMMENT '审核备注',

      `archived_status` VARCHAR(20) DEFAULT '未归档' COMMENT '归档状态',
      `archived_at` DATETIME DEFAULT NULL COMMENT '归档时间',

      `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
      `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',

      UNIQUE KEY `uk_answer_id` (`answer_id`)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='问卷星音视频采集-审核-归档记录表';
    """
    
    try:
        # 连接数据库
        conn = pymysql.connect(
            host=config.DB_HOST,
            port=config.DB_PORT,
            user=config.DB_USER,
            password=config.DB_PASSWORD,
            database=config.DB_NAME,
            charset='utf8mb4'
        )
        
        cursor = conn.cursor()
        
        # 先删除旧表（如果存在）
        print("删除旧表（如果存在）...")
        cursor.execute("DROP TABLE IF EXISTS `wjx_audit_records_v2`")
        
        # 创建新表
        print("创建新表...")
        cursor.execute(create_sql)
        
        conn.commit()
        print("✅ 表创建成功！")
        
        # 验证表结构
        cursor.execute("DESCRIBE wjx_audit_records_v2")
        fields = cursor.fetchall()
        print(f"\n表结构验证（共 {len(fields)} 个字段）：")
        for field in fields:
            print(f"  - {field[0]}: {field[1]}")
        
        cursor.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ 创建表失败: {e}")
        raise

if __name__ == '__main__':
    create_table()
