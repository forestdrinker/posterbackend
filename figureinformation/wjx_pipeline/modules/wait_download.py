"""
下载等待模块：判断浏览器下载是否真正完成
核心：稳定性保障，避免使用 sleep
"""
import time
from pathlib import Path
from .utils import setup_logger, handle_exceptions


logger = setup_logger('wait_download')


@handle_exceptions(logger)
def wait_for_download_complete(download_dir, timeout=300, check_interval=0.5, stable_duration=3):
    """
    等待下载完成
    
    Args:
        download_dir: 下载目录路径
        timeout: 超时时间（秒），默认 300 秒
        check_interval: 检查间隔（秒），默认 0.5 秒
        stable_duration: 文件大小稳定持续时间（秒），默认 3 秒
    
    Returns:
        Path: 最新下载完成的文件路径
    
    Raises:
        TimeoutError: 超时未完成下载
        FileNotFoundError: 下载目录中没有文件
    """
    download_path = Path(download_dir)
    start_time = time.time()
    
    logger.info(f"开始等待下载完成，目录: {download_dir}, 超时: {timeout}秒")
    
    # 记录文件大小的字典 {文件路径: (大小, 稳定开始时间)}
    file_sizes = {}
    
    while True:
        elapsed = time.time() - start_time
        
        # 检查超时
        if elapsed > timeout:
            raise TimeoutError(f"下载超时（{timeout}秒）：{download_dir}")
        
        # 获取当前所有文件（排除临时文件）
        all_files = list(download_path.glob('*'))
        
        # 过滤掉临时文件
        temp_files = [f for f in all_files if f.suffix in ['.crdownload', '.tmp', '.part']]
        normal_files = [f for f in all_files if f.is_file() and f.suffix not in ['.crdownload', '.tmp', '.part']]
        
        # 如果还有临时文件，说明下载未完成
        if temp_files:
            logger.debug(f"检测到临时文件: {[f.name for f in temp_files]}, 继续等待...")
            file_sizes.clear()  # 清空记录，重新开始计时
            time.sleep(check_interval)
            continue
        
        # 如果没有正常文件，继续等待
        if not normal_files:
            logger.debug("下载目录为空，继续等待...")
            time.sleep(check_interval)
            continue
        
        # 检查所有文件的大小是否稳定
        all_stable = True
        current_time = time.time()
        
        for file_path in normal_files:
            try:
                current_size = file_path.stat().st_size
                
                if file_path in file_sizes:
                    prev_size, stable_start = file_sizes[file_path]
                    
                    if current_size == prev_size:
                        # 大小未变，检查是否已稳定足够时间
                        if current_time - stable_start >= stable_duration:
                            logger.debug(f"文件 {file_path.name} 大小稳定: {current_size} bytes")
                        else:
                            all_stable = False
                    else:
                        # 大小改变，重新开始计时
                        logger.debug(f"文件 {file_path.name} 大小变化: {prev_size} -> {current_size}")
                        file_sizes[file_path] = (current_size, current_time)
                        all_stable = False
                else:
                    # 新文件，开始记录
                    file_sizes[file_path] = (current_size, current_time)
                    all_stable = False
                    
            except Exception as e:
                logger.warning(f"读取文件 {file_path} 大小失败: {e}")
                all_stable = False
        
        # 所有文件都稳定，下载完成
        if all_stable and normal_files:
            # 获取最新的文件（按修改时间）
            latest_file = max(normal_files, key=lambda f: f.stat().st_mtime)
            logger.info(f"下载完成: {latest_file.name} ({latest_file.stat().st_size} bytes), 耗时: {elapsed:.1f}秒")
            return latest_file
        
        time.sleep(check_interval)


@handle_exceptions(logger)
def wait_for_multiple_downloads(download_dir, expected_count, timeout=300):
    """
    等待多个文件下载完成
    
    Args:
        download_dir: 下载目录
        expected_count: 期望的文件数量
        timeout: 超时时间（秒）
    
    Returns:
        list[Path]: 下载完成的文件列表
    """
    download_path = Path(download_dir)
    start_time = time.time()
    
    logger.info(f"等待 {expected_count} 个文件下载完成")
    
    while True:
        elapsed = time.time() - start_time
        
        if elapsed > timeout:
            raise TimeoutError(f"下载超时，期望 {expected_count} 个文件")
        
        # 获取所有非临时文件
        all_files = list(download_path.glob('*'))
        temp_files = [f for f in all_files if f.suffix in ['.crdownload', '.tmp', '.part']]
        normal_files = [f for f in all_files if f.is_file() and f.suffix not in ['.crdownload', '.tmp', '.part']]
        
        # 如果还有临时文件，继续等待
        if temp_files:
            time.sleep(0.5)
            continue
        
        # 如果文件数量达到期望，再等待稳定
        if len(normal_files) >= expected_count:
            time.sleep(3)  # 等待文件大小稳定
            
            # 重新检查是否还有临时文件
            all_files = list(download_path.glob('*'))
            temp_files = [f for f in all_files if f.suffix in ['.crdownload', '.tmp', '.part']]
            
            if not temp_files:
                logger.info(f"所有文件下载完成，共 {len(normal_files)} 个")
                return sorted(normal_files, key=lambda f: f.stat().st_mtime)
        
        time.sleep(0.5)


if __name__ == '__main__':
    # 测试
    import sys
    if len(sys.argv) > 1:
        test_dir = sys.argv[1]
        try:
            result = wait_for_download_complete(test_dir, timeout=60)
            print(f"下载完成: {result}")
        except Exception as e:
            print(f"错误: {e}")
    else:
        print("用法: python wait_download.py <下载目录>")
