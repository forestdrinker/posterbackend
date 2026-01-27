"""
审核表管理模块：生成和更新审核 Excel，不覆盖人工审核结果
"""
import pandas as pd
from pathlib import Path
from datetime import datetime
from .utils import setup_logger, Config, handle_exceptions


logger = setup_logger('audit_table')


@handle_exceptions(logger)
def load_survey_excel(excel_path):
    """
    加载问卷 Excel 数据
    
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
def create_audit_table(survey_df, mp3_dir, config=None):
    """
    创建初始审核表
    
    Args:
        survey_df: 问卷数据 DataFrame
        mp3_dir: MP3 文件目录
        config: 配置对象
    
    Returns:
        DataFrame: 审核表
    """
    if config is None:
        config = Config()
    
    mp3_dir = Path(mp3_dir)
    
    logger.info("创建初始审核表")
    
    # 准备审核表数据
    audit_data = []
    
    # 获取所有 MP3 文件
    mp3_files = {f.stem: f for f in mp3_dir.glob('*.mp3')}
    logger.info(f"找到 {len(mp3_files)} 个 MP3 文件")
    
    for idx, row in survey_df.iterrows():
        # 提取关键字段（这里需要根据实际问卷 Excel 的列名调整）
        # 假设列名为：答卷ID, 提交时间, 音视频文件名等
        
        record = {
            config.UNIQUE_KEY_COLUMN: row.get(config.UNIQUE_KEY_COLUMN, idx + 1),
            '提交时间': row.get('提交时间', ''),
            '音视频原始文件名': '',  # 需要从 Excel 中提取或从文件名推断
            'MP3文件路径': '',
            config.STATUS_COLUMN: config.DEFAULT_STATUS,
            config.REMARK_COLUMN: ''
        }
        
        # 尝试匹配 MP3 文件（这里的逻辑需要根据实际情况调整）
        # 假设通过答卷ID或某个唯一标识来匹配
        answer_id = str(record[config.UNIQUE_KEY_COLUMN])
        
        # 简单匹配：查找包含答卷ID的 MP3 文件
        matched_mp3 = None
        for stem, path in mp3_files.items():
            if answer_id in stem:
                matched_mp3 = path
                break
        
        if matched_mp3:
            record['音视频原始文件名'] = matched_mp3.stem
            record['MP3文件路径'] = str(matched_mp3.absolute())
        
        audit_data.append(record)
    
    audit_df = pd.DataFrame(audit_data)
    logger.info(f"创建审核表完成，共 {len(audit_df)} 条记录")
    
    return audit_df


@handle_exceptions(logger)
def update_audit_table(old_audit_df, new_survey_df, mp3_dir, config=None):
    """
    增量更新审核表（不覆盖已审核的记录）
    
    Args:
        old_audit_df: 旧的审核表
        new_survey_df: 新的问卷数据
        mp3_dir: MP3 文件目录
        config: 配置对象
    
    Returns:
        DataFrame: 更新后的审核表
    """
    if config is None:
        config = Config()
    
    logger.info("增量更新审核表")
    
    # 创建新的审核表（包含所有新数据）
    new_audit_df = create_audit_table(new_survey_df, mp3_dir, config)
    
    # 合并：以新表为主，保留旧表的审核状态和备注
    unique_key = config.UNIQUE_KEY_COLUMN
    status_col = config.STATUS_COLUMN
    remark_col = config.REMARK_COLUMN
    
    # 提取旧表的审核信息
    old_audit_info = old_audit_df[[unique_key, status_col, remark_col]].copy()
    old_audit_info.columns = [unique_key, f'{status_col}_old', f'{remark_col}_old']
    
    # 合并
    merged_df = new_audit_df.merge(old_audit_info, on=unique_key, how='left')
    
    # 优先使用旧的审核状态和备注（如果存在）
    merged_df[status_col] = merged_df[f'{status_col}_old'].fillna(merged_df[status_col])
    merged_df[remark_col] = merged_df[f'{remark_col}_old'].fillna(merged_df[remark_col])
    
    # 删除临时列
    merged_df = merged_df.drop(columns=[f'{status_col}_old', f'{remark_col}_old'])
    
    # 统计
    new_count = merged_df[status_col].isna().sum()
    preserved_count = len(merged_df) - new_count
    
    logger.info(f"更新完成: 保留已审核 {preserved_count} 条, 新增 {new_count} 条")
    
    return merged_df


@handle_exceptions(logger)
def save_audit_table(audit_df, output_path):
    """
    保存审核表
    
    Args:
        audit_df: 审核表 DataFrame
        output_path: 输出路径
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"保存审核表: {output_path}")
    
    try:
        audit_df.to_excel(output_path, index=False, engine='openpyxl')
        logger.info(f"保存成功，共 {len(audit_df)} 条记录")
    except Exception as e:
        logger.error(f"保存失败: {e}")
        raise


@handle_exceptions(logger)
def generate_or_update_audit_table(survey_excel=None):
    """
    生成或更新审核表（主入口）
    
    Args:
        survey_excel: 问卷 Excel 路径，为 None 时自动查找
    
    Returns:
        DataFrame: 审核表
    """
    config = Config()
    
    # 自动查找问卷 Excel
    if survey_excel is None:
        excel_files = list(config.DOWNLOAD_DIR.glob('*.xls*'))
        excel_files = [f for f in excel_files if not f.name.startswith('审核表')]
        
        if not excel_files:
            raise FileNotFoundError(f"未找到问卷 Excel: {config.DOWNLOAD_DIR}")
        
        survey_excel = max(excel_files, key=lambda f: f.stat().st_mtime)
        logger.info(f"自动选择最新 Excel: {survey_excel.name}")
    
    # 加载问卷数据
    survey_df = load_survey_excel(survey_excel)
    
    # 审核表路径
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    audit_file = config.AUDIT_DIR / f'审核表_{timestamp}.xlsx'
    
    # 查找是否已有审核表
    existing_audit_files = sorted(config.AUDIT_DIR.glob('审核表_*.xlsx'))
    
    if existing_audit_files:
        # 加载最新的审核表
        latest_audit_file = existing_audit_files[-1]
        logger.info(f"发现已有审核表: {latest_audit_file.name}")
        
        old_audit_df = pd.read_excel(latest_audit_file)
        
        # 增量更新
        audit_df = update_audit_table(old_audit_df, survey_df, config.MP3_DIR, config)
    else:
        # 首次创建
        logger.info("首次创建审核表")
        audit_df = create_audit_table(survey_df, config.MP3_DIR, config)
    
    # 保存
    save_audit_table(audit_df, audit_file)
    
    logger.info("=" * 60)
    logger.info(f"审核表已生成: {audit_file}")
    logger.info("=" * 60)
    
    return audit_df


if __name__ == '__main__':
    # 测试
    try:
        audit_df = generate_or_update_audit_table()
        print(audit_df.head())
    except Exception as e:
        logger.error(f"生成审核表失败: {e}")
