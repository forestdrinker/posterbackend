"""
数据库模块：MySQL 连接和 wjx_audit_records_v2 表操作
"""
import pymysql
from pymysql.cursors import DictCursor
from datetime import datetime
from contextlib import contextmanager
from .utils import setup_logger, Config, handle_exceptions


logger = setup_logger('database')


class Database:
    """MySQL 数据库管理类"""
    
    def __init__(self, config=None):
        self.config = config or Config()
        self._connection = None
    
    @contextmanager
    def get_connection(self):
        """获取数据库连接（上下文管理器）"""
        conn = None
        try:
            conn = pymysql.connect(
                host=self.config.DB_HOST,
                port=self.config.DB_PORT,
                user=self.config.DB_USER,
                password=self.config.DB_PASSWORD,
                database=self.config.DB_NAME,
                charset='utf8mb4',
                cursorclass=DictCursor,
                connect_timeout=self.config.DB_CONNECT_TIMEOUT,
                read_timeout=self.config.DB_READ_TIMEOUT,
                write_timeout=self.config.DB_WRITE_TIMEOUT
            )
            # 某些情况下需要 ping 一下确保连接存活
            conn.ping(reconnect=True)
            logger.debug(f"数据库连接成功: {self.config.DB_NAME}")
            yield conn
            conn.commit()
        except Exception as e:
            logger.error(f"数据库连接失败: {e}")
            if conn:
                conn.rollback()
            raise
        finally:
            if conn:
                conn.close()
    
    @handle_exceptions(logger)
    def test_connection(self):
        """测试数据库连接"""
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                logger.info("数据库连接测试成功")
                return True
    
    @handle_exceptions(logger)
    def upsert_record(self, record_data):
        """
        插入或更新记录（幂等写入）
        
        核心规则：
        - 按 answer_id 做 upsert
        - 如果记录已存在且 audit_status 不为空，则不覆盖审核相关字段
        - 否则更新所有字段
        
        Args:
            record_data: dict，包含记录数据
        
        Returns:
            bool: 成功返回 True
        """
        answer_id = record_data.get('answer_id')
        
        if not answer_id:
            logger.error("answer_id 不能为空")
            return False
        
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                # 检查记录是否存在
                cursor.execute(
                    "SELECT audit_status, audit_remark FROM wjx_audit_records_v2 WHERE answer_id = %s",
                    (answer_id,)
                )
                existing = cursor.fetchone()
                
                if existing:
                    # 记录存在，判断是否有审核状态
                    has_audit = existing['audit_status'] and existing['audit_status'].strip()
                    
                    if has_audit:
                        # 已审核，仅更新非审核字段
                        logger.info(f"记录 {answer_id} 已审核，仅更新基础信息")
                        
                        update_sql = """
                            UPDATE wjx_audit_records_v2 SET
                                survey_id = %s,
                                half_body_photo_path = %s,
                                full_body_photo_path = %s,
                                original_media_path = %s,
                                mp3_path = %s,
                                name = %s,
                                title = %s,
                                updated_at = NOW()
                            WHERE answer_id = %s
                        """
                        
                        cursor.execute(update_sql, (
                            record_data.get('survey_id'),
                            record_data.get('half_body_photo_path'),
                            record_data.get('full_body_photo_path'),
                            record_data.get('original_media_path'),
                            record_data.get('mp3_path'),
                            record_data.get('name'),
                            record_data.get('title'),
                            answer_id
                        ))
                    else:
                        # 未审核，更新所有字段
                        logger.info(f"记录 {answer_id} 未审核，全量更新")
                        
                        update_sql = """
                            UPDATE wjx_audit_records_v2 SET
                                survey_id = %s,
                                half_body_photo_path = %s,
                                full_body_photo_path = %s,
                                original_media_path = %s,
                                mp3_path = %s,
                                name = %s,
                                title = %s,
                                audit_status = %s,
                                audit_remark = %s,
                                updated_at = NOW()
                            WHERE answer_id = %s
                        """
                        
                        cursor.execute(update_sql, (
                            record_data.get('survey_id'),
                            record_data.get('half_body_photo_path'),
                            record_data.get('full_body_photo_path'),
                            record_data.get('original_media_path'),
                            record_data.get('mp3_path'),
                            record_data.get('name'),
                            record_data.get('title'),
                            record_data.get('audit_status', '待审核'),
                            record_data.get('audit_remark', ''),
                            answer_id
                        ))
                else:
                    # 记录不存在，插入新记录
                    logger.info(f"新增记录 {answer_id}")
                    
                    insert_sql = """
                        INSERT INTO wjx_audit_records_v2 (
                            survey_id, answer_id, half_body_photo_path, full_body_photo_path,
                            original_media_path, mp3_path, name, title,
                            audit_status, audit_remark, archived_status,
                            created_at, updated_at
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW()
                        )
                    """
                    
                    cursor.execute(insert_sql, (
                        record_data.get('survey_id'),
                        answer_id,
                        record_data.get('half_body_photo_path'),
                        record_data.get('full_body_photo_path'),
                        record_data.get('original_media_path'),
                        record_data.get('mp3_path'),
                        record_data.get('name'),
                        record_data.get('title'),
                        record_data.get('audit_status', '待审核'),
                        record_data.get('audit_remark', ''),
                        record_data.get('archived_status', '未归档')
                    ))
                
                conn.commit()
                logger.debug(f"记录 {answer_id} 写入成功")
                return True
    
    @handle_exceptions(logger)
    def batch_upsert(self, records):
        """
        批量插入/更新记录
        
        Args:
            records: list[dict]，记录列表
        
        Returns:
            dict: {'success': count, 'failed': count, 'errors': []}
        """
        stats = {'success': 0, 'failed': 0, 'errors': []}
        
        for record in records:
            try:
                if self.upsert_record(record):
                    stats['success'] += 1
                else:
                    stats['failed'] += 1
            except Exception as e:
                stats['failed'] += 1
                answer_id = record.get('answer_id', 'unknown')
                error_msg = f"{answer_id}: {str(e)}"
                stats['errors'].append(error_msg)
                logger.error(f"记录写入失败: {error_msg}")
        
        logger.info(f"批量写入完成: 成功 {stats['success']} 条, 失败 {stats['failed']} 条")
        
        return stats
    
    @handle_exceptions(logger)
    def get_records_for_archive(self):
        """
        获取需要归档的记录（audit_status = 通过/驳回 且 archived_status = 未归档）
        
        Returns:
            list[dict]: 记录列表
        """
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                sql = """
                    SELECT * FROM wjx_audit_records_v2
                    WHERE audit_status IN ('通过', '驳回')
                      AND (archived_status = '未归档' OR archived_status IS NULL)
                """
                cursor.execute(sql)
                records = cursor.fetchall()
                
                logger.info(f"查询到 {len(records)} 条待归档记录")
                return records
    
    @handle_exceptions(logger)
    def mark_as_archived(self, answer_id):
        """
        标记记录为已归档
        
        Args:
            answer_id: 答卷ID
        
        Returns:
            bool: 成功返回 True
        """
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                sql = """
                    UPDATE wjx_audit_records_v2
                    SET archived_status = '已归档',
                        archived_at = NOW(),
                        updated_at = NOW()
                    WHERE answer_id = %s
                """
                cursor.execute(sql, (answer_id,))
                conn.commit()
                
                logger.debug(f"记录 {answer_id} 已标记为归档")
                return True


if __name__ == '__main__':
    # 测试
    try:
        db = Database()
        db.test_connection()
        
        # 测试插入
        test_record = {
            'survey_id': 'test_survey',
            'answer_id': 'test_answer_001',
            'name': '测试用户',
            'title': '测试标题',
            'mp3_path': '/path/to/test.mp3'
        }
        
        db.upsert_record(test_record)
        print("数据库测试成功")
        
    except Exception as e:
        logger.error(f"数据库测试失败: {e}")
