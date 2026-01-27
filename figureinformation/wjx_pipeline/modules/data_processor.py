"""
数据处理模块：将问卷 Excel 和 MP3 文件信息写入 MySQL
替代原有的 audit_table.py
"""
import pandas as pd
from pathlib import Path
from .utils import setup_logger, Config, handle_exceptions, get_project_root
from .database import Database


import re
logger = setup_logger('data_processor')


@handle_exceptions(logger)
def load_survey_excel(excel_path):
    """
    加载问卷 Excel
    
    Args:
        excel_path: Excel 文件路径
    
    Returns:
        DataFrame: 问卷数据
    """
    excel_path = Path(excel_path)
    
    if not excel_path.exists():
        raise FileNotFoundError(f"问卷 Excel 不存在: {excel_path}")
    
    logger.info(f"加载问卷数据: {excel_path.name}")
    
    try:
        df = pd.read_excel(excel_path)
        logger.info(f"加载成功，共 {len(df)} 条答卷")
        return df
    except Exception as e:
        logger.error(f"加载 Excel 失败: {e}")
        raise


@handle_exceptions(logger)
def extract_record_from_row(row, survey_id, mp3_files_map, config=None):
    """
    从 Excel 行中提取记录数据
    
    问卷字段：
    - 半身定妆照（1张）
    - 全身定妆照（1张）
    - 声音素材（音频或视频，1个文件）
    - 姓名
    - 个人Title（≤8字）
    
    Args:
        row: DataFrame 行
        survey_id: 问卷 ID
        mp3_files_map: {stem: Path} MP3 文件映射
        config: 配置对象
    
    Returns:
        dict: 记录数据
    """
    if config is None:
        config = Config()
    
    # 提取答卷 ID（必需）
    answer_id = None
    for col in row.index:
        if any(k in str(col) for k in ['序号', '答卷ID', 'id']):
             # 排除 "来源详情", "来自IP" 等干扰
             if '来源' not in str(col) and 'IP' not in str(col):
                answer_id = row.get(col)
                break
    
    if answer_id is None:
        answer_id = row.name + 1  # 使用行索引
    
    answer_id = str(answer_id).strip()
    
    # 辅助函数：模糊查找列值
    def get_column_value(keywords):
        for col in row.index:
            if any(k in str(col) for k in keywords):
                val = row.get(col)
                if pd.notna(val):
                    return str(val).strip()
        return ''

    # 提取用户信息
    name = get_column_value(['姓名', 'Name'])
    
    # 提取个人Title
    title = get_column_value(['Title', 'title', '头衔'])
    if title and len(title) > 8:
        logger.warning(f"答卷 {answer_id}: Title 超过8字，截断为 '{title[:8]}'")
        title = title[:8]
    
    # 提取照片路径（Excel里存的是文件名/URL，需结合文件系统）
    # 注意：Excel里存的通常是上传时的文件名，或者问卷星生成的链接
    # 这里我们主要依赖从 Excel 里读到的文件名来 "辅助" 确认，或者直接用 answer_id 找文件
    # 但用户反馈 "没有传东西"，说明 Excel 里的列没读到。
    
    half_body_val = get_column_value(['半身', '半身照'])
    full_body_val = get_column_value(['全身', '全身照'])

    # 实际上，照片文件应该也在 extracted 文件夹里？
    # 如果用户只下载了 Excel 和 附件Zip（通常包含所有上传的文件）
    # 我们需要去 extracted 文件夹里找对应的图片文件
    
    half_body_photo = ''
    full_body_photo = ''
    
    # 尝试在解压目录找图片
    # 假设文件名包含 answer_id
    image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp']
    
    pattern = re.compile(f'^(序号)?{re.escape(answer_id)}_')
    
    candidates = list(config.EXTRACTED_DIR.rglob('*'))
    for f in candidates:
        if not f.is_file(): continue
        
        if pattern.match(f.name):
            # 检查是否是图片
            if f.suffix.lower() in image_extensions:
                # 简单启发式：文件名包含 "半身" 或 "全身"
                if '半身' in f.name:
                    half_body_photo = str(f.absolute())
                elif '全身' in f.name:
                    full_body_photo = str(f.absolute())
                else:
                    # 如果没明确标记，根据 Excel 里的值尝试匹配
                    # 这里先略过复杂逻辑，防止误判
                    pass
    
    # 如果文件系统没找到明确的半身/全身标记，且 Excel 里有值，可以尝试记录 Excel 的值
    # 但根据 feedback，用户似乎更关心文件路径
    
    # 匹配 MP3 和 原始媒体
    mp3_path_str = ''
    original_media_path_str = ''
    
    for stem, path in mp3_files_map.items():
        if pattern.match(stem):
            mp3_path_str = str(path.absolute())
            
            # 尝试找原始文件 (排除 MP3 和 图片)
            # 重新遍历 candidates
            for f in candidates:
                if f.is_file() and f.name != path.name: # 不是生成的mp3本身
                   if pattern.match(f.name):
                        # 排除图片和 Excel
                        if f.suffix.lower() not in image_extensions and f.suffix.lower() not in ['.xlsx', '.xls', '.mp3']:
                             # 排除掉转换后的 mp3 (虽前面已排除，双重保险)
                             original_media_path_str = str(f.absolute())
                             break
            break
            
    # --- 统一转换为相对路径 ---
    project_root = get_project_root()
    
    def to_relative(abs_path_str):
        if not abs_path_str:
            return None
        try:
            p = Path(abs_path_str)
            # relative_to 需要路径在 root 下
            rel = p.relative_to(project_root)
            # 统一使用正斜杠 /
            return str(rel).replace('\\', '/')
        except Exception:
            # 如果不在项目目录下，或者是网络路径等，保持原样（或按需处理）
            return abs_path_str

    record = {
        'survey_id': survey_id,
        'answer_id': answer_id,
        'half_body_photo_path': to_relative(half_body_photo),
        'full_body_photo_path': to_relative(full_body_photo),
        'original_media_path': to_relative(original_media_path_str),
        'mp3_path': to_relative(mp3_path_str),
        'name': name,
        'title': title,
        'audit_status': '待审核',
        'audit_remark': '',
        'archived_status': '未归档'
    }
    
    logger.debug(f"提取记录: {answer_id} - {name} - MP3: {'有' if record['mp3_path'] else '无'}")
    
    return record


@handle_exceptions(logger)
def process_and_write_to_db(survey_excel=None):
    """
    处理问卷数据并写入 MySQL
    
    Args:
        survey_excel: 问卷 Excel 路径，为 None 时自动查找
    
    Returns:
        dict: 写入统计
    """
    config = Config()
    
    # 自动查找问卷 Excel
    if survey_excel is None:
        excel_files = list(config.DOWNLOAD_DIR.glob('*.xls*'))
        excel_files = [f for f in excel_files if not f.name.startswith('~')]
        
        if not excel_files:
            raise FileNotFoundError(f"未找到问卷 Excel: {config.DOWNLOAD_DIR}")
        
        survey_excel = max(excel_files, key=lambda f: f.stat().st_mtime)
        logger.info(f"自动选择最新 Excel: {survey_excel.name}")
    
    # 加载问卷数据
    survey_df = load_survey_excel(survey_excel)
    
    # 获取所有 MP3 文件
    mp3_files_map = {f.stem: f for f in config.MP3_DIR.glob('*.mp3')}
    logger.info(f"找到 {len(mp3_files_map)} 个 MP3 文件")
    
    # 提取记录
    records = []
    for idx, row in survey_df.iterrows():
        try:
            record = extract_record_from_row(row, config.WJX_SURVEY_ID, mp3_files_map, config)
            records.append(record)
        except Exception as e:
            logger.warning(f"第 {idx + 1} 行数据提取失败: {e}")
    
    logger.info(f"提取到 {len(records)} 条记录")
    
    # 写入数据库
    db = Database(config)
    stats = db.batch_upsert(records)
    
    logger.info("=" * 60)
    logger.info("数据写入 MySQL 完成")
    logger.info(f"成功: {stats['success']} 条")
    logger.info(f"失败: {stats['failed']} 条")
    
    if stats['errors']:
        logger.warning("错误详情:")
        for error in stats['errors']:
            logger.warning(f"  - {error}")
    
    logger.info("=" * 60)
    
    return stats


if __name__ == '__main__':
    # 测试
    try:
        stats = process_and_write_to_db()
        print(f"成功: {stats['success']}, 失败: {stats['failed']}")
    except Exception as e:
        logger.error(f"处理失败: {e}")
