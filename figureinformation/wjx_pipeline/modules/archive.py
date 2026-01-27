"""
归档模块：根据 MySQL 中的审核状态归档文件，并回写归档状态
"""
import shutil
from pathlib import Path
from .utils import setup_logger, Config, handle_exceptions
from .database import Database


logger = setup_logger('archive')


@handle_exceptions(logger)
def archive_files():
    """
    从 MySQL 读取待归档记录，归档文件并回写状态
    
    Returns:
        dict: 归档统计 {'pass': count, 'reject': count, 'skipped': count, 'errors': []}
    """
    config = Config()
    db = Database(config)
    
    # 从数据库获取待归档记录
    records = db.get_records_for_archive()
    
    if not records:
        logger.info("没有待归档的记录")
        return {'pass': 0, 'reject': 0, 'skipped': 0, 'errors': []}
    
    logger.info(f"开始归档，共 {len(records)} 条待归档记录")
    
    stats = {
        'pass': 0,
        'reject': 0,
        'skipped': 0,
        'errors': []
    }
    
    for record in records:
        answer_id = record['answer_id']
        audit_status = record.get('audit_status', '').strip()
        mp3_path = record.get('mp3_path', '')
        
        if not mp3_path:
            logger.warning(f"记录 {answer_id}: MP3 路径为空，跳过")
            stats['skipped'] += 1
            continue
        
        mp3_file = Path(mp3_path)
        
        if not mp3_file.exists():
            logger.warning(f"记录 {answer_id}: MP3 文件不存在: {mp3_file}")
            stats['skipped'] += 1
            stats['errors'].append(f"{answer_id}: 文件不存在")
            continue
        
        try:
            # 根据审核状态归档
            if audit_status == '通过':
                dest_dir = config.ARCHIVE_PASS_DIR
                dest_file = dest_dir / mp3_file.name
                
                if not dest_file.exists():
                    shutil.copy2(mp3_file, dest_file)
                    logger.info(f"归档到 pass: {mp3_file.name}")
                    stats['pass'] += 1
                    
                    # 回写数据库
                    db.mark_as_archived(answer_id)
                else:
                    logger.debug(f"已存在，标记归档: {mp3_file.name}")
                    db.mark_as_archived(answer_id)
                    stats['skipped'] += 1
                    
            elif audit_status == '驳回':
                dest_dir = config.ARCHIVE_REJECT_DIR
                dest_file = dest_dir / mp3_file.name
                
                if not dest_file.exists():
                    shutil.copy2(mp3_file, dest_file)
                    logger.info(f"归档到 reject: {mp3_file.name}")
                    stats['reject'] += 1
                    
                    # 回写数据库
                    db.mark_as_archived(answer_id)
                else:
                    logger.debug(f"已存在，标记归档: {mp3_file.name}")
                    db.mark_as_archived(answer_id)
                    stats['skipped'] += 1
            else:
                logger.warning(f"记录 {answer_id}: 未知审核状态 '{audit_status}'")
                stats['skipped'] += 1
                
        except Exception as e:
            logger.error(f"归档失败: {answer_id}, 错误: {e}")
            stats['errors'].append(f"{answer_id}: {str(e)}")
            stats['skipped'] += 1
    
    # 输出统计
    logger.info("=" * 60)
    logger.info("归档完成")
    logger.info(f"通过: {stats['pass']} 个")
    logger.info(f"驳回: {stats['reject']} 个")
    logger.info(f"跳过: {stats['skipped']} 个")
    
    if stats['errors']:
        logger.warning(f"错误: {len(stats['errors'])} 个")
        for error in stats['errors']:
            logger.warning(f"  - {error}")
    
    logger.info("=" * 60)
    
    return stats


if __name__ == '__main__':
    # 测试
    try:
        stats = archive_files()
        print(f"通过: {stats['pass']}, 驳回: {stats['reject']}, 跳过: {stats['skipped']}")
    except Exception as e:
        logger.error(f"归档失败: {e}")
