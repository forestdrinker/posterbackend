"""
解压与转码模块：解压附件并转为 MP3
"""
import zipfile
import subprocess
from pathlib import Path
from .utils import setup_logger, Config, handle_exceptions, check_ffmpeg


logger = setup_logger('unzip_convert')


@handle_exceptions(logger)
def extract_zip(zip_path, extract_to):
    """
    解压 ZIP 文件
    
    Args:
        zip_path: ZIP 文件路径
        extract_to: 解压目标目录
    
    Returns:
        list[Path]: 解压出的文件列表
    """
    zip_path = Path(zip_path)
    extract_to = Path(extract_to)
    
    if not zip_path.exists():
        raise FileNotFoundError(f"ZIP 文件不存在: {zip_path}")
    
    logger.info(f"开始解压: {zip_path.name} -> {extract_to}")
    
    extracted_files = []
    
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            # 获取所有文件列表
            file_list = zip_ref.namelist()
            logger.info(f"ZIP 文件包含 {len(file_list)} 个文件")
            
            # 解压所有文件
            zip_ref.extractall(extract_to)
            
            # 收集解压后的文件路径
            for file_name in file_list:
                file_path = extract_to / file_name
                if file_path.is_file():
                    extracted_files.append(file_path)
            
            logger.info(f"解压完成，共 {len(extracted_files)} 个文件")
            
    except zipfile.BadZipFile:
        logger.error(f"无效的 ZIP 文件: {zip_path}")
        raise
    except Exception as e:
        logger.error(f"解压失败: {e}")
        raise
    
    return extracted_files


@handle_exceptions(logger)
def convert_to_mp3(input_file, output_dir, bitrate='128k', sample_rate=44100):
    """
    使用 FFmpeg 转换音视频为 MP3
    
    Args:
        input_file: 输入文件路径
        output_dir: 输出目录
        bitrate: 音频比特率，默认 128k
        sample_rate: 采样率，默认 44100
    
    Returns:
        Path: 输出的 MP3 文件路径，失败返回 None
    """
    input_file = Path(input_file)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 生成输出文件名（保持原名，改后缀）
    output_file = output_dir / f"{input_file.stem}.mp3"
    
    logger.info(f"转码: {input_file.name} -> {output_file.name}")
    
    # FFmpeg 命令
    cmd = [
        'ffmpeg',
        '-i', str(input_file),      # 输入文件
        '-vn',                        # 忽略视频流
        '-ab', bitrate,              # 音频比特率
        '-ar', str(sample_rate),     # 采样率
        '-y',                         # 覆盖已存在的文件
        str(output_file)             # 输出文件
    ]
    
    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        output, _ = process.communicate(timeout=300)
        
        if process.returncode == 0:
            logger.info(f"转码成功: {output_file.name}")
            return output_file
        else:
            logger.error(f"转码失败: {input_file.name}")
            logger.error(f"FFmpeg 错误: {output}")
            return None
            
    except subprocess.TimeoutExpired:
        logger.error(f"转码超时: {input_file.name}")
        return None
    except FileNotFoundError:
        logger.error("FFmpeg 未找到，请确保已安装并添加到 PATH")
        return None
    except Exception as e:
        logger.error(f"转码异常: {input_file.name}, 错误: {e}", exc_info=True)
        return None


@handle_exceptions(logger)
def batch_convert(input_dir, output_dir, bitrate='128k', sample_rate=44100):
    """
    批量转换目录中的所有音视频文件为 MP3
    
    Args:
        input_dir: 输入目录
        output_dir: 输出目录
        bitrate: 音频比特率
        sample_rate: 采样率
    
    Returns:
        dict: {'success': [成功列表], 'failed': [失败列表]}
    """
    input_dir = Path(input_dir)
    
    # 支持的音视频格式
    supported_exts = [
        '.mp3', '.wav', '.flac', '.aac', '.m4a', '.wma', '.ogg',  # 音频
        '.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm'   # 视频
    ]
    
    # 收集所有音视频文件
    media_files = []
    for ext in supported_exts:
        media_files.extend(input_dir.rglob(f'*{ext}'))
    
    logger.info(f"找到 {len(media_files)} 个音视频文件")
    
    results = {'success': [], 'failed': []}
    
    for i, file in enumerate(media_files, 1):
        logger.info(f"处理进度: {i}/{len(media_files)}")
        
        output_file = convert_to_mp3(file, output_dir, bitrate, sample_rate)
        
        if output_file:
            results['success'].append(output_file)
        else:
            results['failed'].append(file)
    
    logger.info("=" * 60)
    logger.info(f"批量转码完成: 成功 {len(results['success'])} 个, 失败 {len(results['failed'])} 个")
    logger.info("=" * 60)
    
    if results['failed']:
        logger.warning(f"失败文件: {[f.name for f in results['failed']]}")
    
    return results


@handle_exceptions(logger)
def process_attachments(zip_file=None):
    """
    完整流程：解压 + 转码
    
    Args:
        zip_file: ZIP 文件路径，为 None 时自动查找最新的 ZIP
    
    Returns:
        dict: 转码结果
    """
    config = Config()
    
    # 检查 FFmpeg
    if not check_ffmpeg():
        raise RuntimeError("FFmpeg 未安装或不可用，请先安装 FFmpeg")
    
    # 自动查找 ZIP 文件
    if zip_file is None:
        zip_files = list(config.DOWNLOAD_DIR.glob('*.zip'))
        if not zip_files:
            raise FileNotFoundError(f"未找到 ZIP 文件: {config.DOWNLOAD_DIR}")
        zip_file = max(zip_files, key=lambda f: f.stat().st_mtime)
        logger.info(f"自动选择最新 ZIP: {zip_file.name}")
    
    # 解压
    logger.info("步骤 1/2: 解压附件")
    extracted_files = extract_zip(zip_file, config.EXTRACTED_DIR)
    
    # 转码
    logger.info("步骤 2/2: 批量转码为 MP3")
    results = batch_convert(
        config.EXTRACTED_DIR,
        config.MP3_DIR,
        bitrate=config.AUDIO_BITRATE,
        sample_rate=config.AUDIO_SAMPLE_RATE
    )
    
    return results


if __name__ == '__main__':
    # 测试
    try:
        results = process_attachments()
        print(f"成功: {len(results['success'])} 个")
        print(f"失败: {len(results['failed'])} 个")
    except Exception as e:
        logger.error(f"处理失败: {e}")
