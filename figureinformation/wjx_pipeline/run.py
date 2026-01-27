"""
主入口：一键执行完整流程
"""
import sys
import argparse
from pathlib import Path

# 添加 modules 到路径
sys.path.insert(0, str(Path(__file__).parent / 'modules'))

from modules.utils import setup_logger, Config, check_ffmpeg
from modules.wjx_download import download_all
from modules.unzip_convert import process_attachments
from modules.data_processor import process_and_write_to_db
from modules.archive import archive_files
from modules.database import Database


logger = setup_logger('run')


def run_pipeline(skip_download=False, skip_convert=False, skip_db_write=False, skip_archive=False):
    """
    完整流程
    
    Args:
        skip_download: 跳过下载步骤
        skip_convert: 跳过转码步骤
        skip_db_write: 跳过数据库写入步骤
        skip_archive: 跳过归档步骤
    """
    logger.info("=" * 80)
    logger.info("问卷星音视频自动化处理流程 - 开始")
    logger.info("=" * 80)
    
    try:
        # 加载并验证配置
        config = Config()
        config.validate()
        logger.info("配置加载成功")
        
        # 测试数据库连接
        if not skip_db_write:
            db = Database(config)
            if db.test_connection():
                logger.info("MySQL 连接测试通过")
            else:
                logger.error("MySQL 连接失败，请检查配置")
                return False
        
        # 检查 FFmpeg
        if not skip_convert:
            if not check_ffmpeg():
                logger.error("FFmpeg 未安装或不可用，请先安装 FFmpeg 并添加到 PATH")
                logger.error("跳过转码步骤，或使用 --skip-convert 参数")
                return False
            logger.info("FFmpeg 检测通过")
        
        # 步骤 1: 下载
        if not skip_download:
            logger.info("\n" + "=" * 80)
            logger.info("步骤 1/4: 下载问卷数据和附件")
            logger.info("=" * 80)
            
            excel_file, attach_file = download_all()
            logger.info(f"下载完成: Excel={excel_file.name}, 附件={attach_file.name}")
        else:
            logger.info("跳过下载步骤")
        
        # 步骤 2: 解压和转码
        if not skip_convert:
            logger.info("\n" + "=" * 80)
            logger.info("步骤 2/4: 解压附件并转码为 MP3")
            logger.info("=" * 80)
            
            results = process_attachments()
            logger.info(f"转码完成: 成功={len(results['success'])} 个, 失败={len(results['failed'])} 个")
        else:
            logger.info("跳过转码步骤")
        
        # 步骤 3: 写入 MySQL
        if not skip_db_write:
            logger.info("\n" + "=" * 80)
            logger.info("步骤 3/4: 处理数据并写入 MySQL")
            logger.info("=" * 80)
            
            stats = process_and_write_to_db()
            logger.info(f"数据写入完成: 成功={stats['success']} 条, 失败={stats['failed']} 条")
            
            logger.info("\n" + "!" * 80)
            logger.info("请在 MySQL 数据库中填写审核状态（通过/驳回）和备注")
            logger.info("审核完成后，重新运行本程序并使用 --only-archive 参数进行归档")
            logger.info("!" * 80)
        else:
            logger.info("跳过数据库写入步骤")
        
        # 步骤 4: 归档
        if not skip_archive:
            logger.info("\n" + "=" * 80)
            logger.info("步骤 4/4: 根据审核状态归档文件")
            logger.info("=" * 80)
            
            stats = archive_files()
            logger.info(f"归档完成: 通过={stats['pass']} 个, 驳回={stats['reject']} 个")
        else:
            logger.info("跳过归档步骤")
        
        logger.info("\n" + "=" * 80)
        logger.info("问卷星音视频自动化处理流程 - 完成")
        logger.info("=" * 80)
        
        return True
        
    except KeyboardInterrupt:
        logger.warning("\n用户中断")
        return False
    except Exception as e:
        logger.error(f"\n流程执行失败: {e}", exc_info=True)
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='问卷星音视频自动化处理系统（MySQL版）',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  完整流程:        python run.py
  仅下载:          python run.py --only-download
  仅归档:          python run.py --only-archive
  跳过下载:        python run.py --skip-download
        """
    )
    
    # 参数组：跳过某些步骤
    parser.add_argument('--skip-download', action='store_true', help='跳过下载步骤')
    parser.add_argument('--skip-convert', action='store_true', help='跳过转码步骤')
    parser.add_argument('--skip-db-write', action='store_true', help='跳过数据库写入步骤')
    parser.add_argument('--skip-archive', action='store_true', help='跳过归档步骤')
    
    # 参数组：仅执行某个步骤
    parser.add_argument('--only-download', action='store_true', help='仅执行下载步骤')
    parser.add_argument('--only-convert', action='store_true', help='仅执行转码步骤')
    parser.add_argument('--only-db-write', action='store_true', help='仅执行数据库写入步骤')
    parser.add_argument('--only-archive', action='store_true', help='仅执行归档步骤')
    
    args = parser.parse_args()
    
    # 处理 --only-* 参数
    if args.only_download:
        args.skip_convert = True
        args.skip_db_write = True
        args.skip_archive = True
    elif args.only_convert:
        args.skip_download = True
        args.skip_db_write = True
        args.skip_archive = True
    elif args.only_db_write:
        args.skip_download = True
        args.skip_convert = True
        args.skip_archive = True
    elif args.only_archive:
        args.skip_download = True
        args.skip_convert = True
        args.skip_db_write = True
    
    # 运行流程
    success = run_pipeline(
        skip_download=args.skip_download,
        skip_convert=args.skip_convert,
        skip_db_write=args.skip_db_write,
        skip_archive=args.skip_archive
    )
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
