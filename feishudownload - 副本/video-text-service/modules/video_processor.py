"""
视频处理模块：下载视频并转换为 mp3
"""
import os
import uuid
import requests
from pathlib import Path
import ffmpeg
from utils.logger import logger
from config import config


class VideoProcessor:
    def __init__(self):
        self.temp_dir = Path(config.TEMP_DIR)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
    
    def _resolve_url(self, url: str) -> str:
        """解析短链接获取真实 URL"""
        if 'v.douyin.com' not in url:
            return url
        try:
            logger.info(f"正在解析短链接: {url}")
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            # 显式禁用代理并忽略 SSL 证书
            proxies = {"http": None, "https": None}
            response = requests.get(url, headers=headers, allow_redirects=True, timeout=10, verify=False, proxies=proxies)
            logger.info(f"解析成功: {response.url}")
            return response.url
        except Exception as e:
            logger.warning(f"解析短链接失败 {url}: {e}")
            return url

    def download_video(self, video_url: str) -> str:
        """
        下载视频到临时目录 (使用 yt-dlp)
        
        Args:
            video_url: 视频 URL
            
        Returns:
            本地视频文件路径
        """
        try:
            # 强行移除环境变量中的代理设置
            for env_key in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']:
                os.environ.pop(env_key, None)

            # 解析短链接
            real_url = self._resolve_url(video_url)
            logger.info(f"开始下载视频 (yt-dlp): {real_url}")
            
            # 生成唯一文件名
            file_id = uuid.uuid4().hex
            # yt-dlp will handle extension, but we need a template
            # We use %(ext)s to let yt-dlp decide the best container
            output_template = str(self.temp_dir / f"{file_id}.%(ext)s")
            
            import yt_dlp
            
            # 尝试列表：手动文件 > 浏览器 Cookie > 无 Cookie 下载
            browsers = ['file', 'chrome', 'edge', 'none']
            downloaded_file = None
            last_error = ""

            for browser in browsers:
                try:
                    common_opts = {
                        'outtmpl': output_template,
                        'quiet': True,
                        'no_warnings': True,
                        'format': 'best',
                        'proxy': '', # 显式禁用代理
                        'nocheckcertificate': True, # 显式禁用 SSL 检查
                        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                        'referer': 'https://www.douyin.com/',
                    }

                    if browser == 'file':
                        cookie_file = Path("cookies.txt")
                        if not cookie_file.exists():
                            continue
                        logger.info("检测到手动 cookies.txt，优先使用该文件...")
                        ydl_opts = {**common_opts, 'cookiefile': str(cookie_file)}
                    elif browser == 'none':
                        logger.info("正在尝试无 Cookie 下载 (Fallback)...")
                        ydl_opts = common_opts
                    else:
                        logger.info(f"正在尝试使用 {browser} 的 Cookie 下载...")
                        ydl_opts = {**common_opts, 'cookiesfrombrowser': (browser,)}
                    
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        info = ydl.extract_info(real_url, download=True)
                        if 'requested_downloads' in info:
                            downloaded_file = info['requested_downloads'][0]['filepath']
                        else:
                            downloaded_file = ydl.prepare_filename(info)
                    
                    if downloaded_file and Path(downloaded_file).exists():
                        break # 成功！
                except Exception as b_err:
                    last_error = str(b_err)
                    logger.warning(f"使用 {browser} 尝试失败: {last_error}")
                    continue

            if not downloaded_file or not Path(downloaded_file).exists():
                raise Exception(f"所有浏览器 Cookie 尝试均失败。最后错误: {last_error}")
            
            video_path = Path(downloaded_file)
            
            if not video_path.exists():
                raise FileNotFoundError(f"yt-dlp 下载但未找到文件: {video_path}")
            
            # Check size
            file_size = video_path.stat().st_size
            if file_size > config.MAX_VIDEO_SIZE_MB * 1024 * 1024:
                raise ValueError(f"视频文件过大: {file_size / 1024 / 1024:.2f}MB")
                
            logger.info(f"视频下载完成: {video_path}")
            return str(video_path)
            
        except Exception as e:
            logger.error(f"下载视频失败: {str(e)}")
            raise
    
    def convert_to_mp3(self, video_path: str) -> str:
        """
        使用 ffmpeg 将视频转换为 mp3
        
        Args:
            video_path: 视频文件路径
            
        Returns:
            mp3 文件路径
        """
        try:
            logger.info(f"开始转换视频为 mp3: {video_path}")
            
            mp3_path = str(Path(video_path).with_suffix('.mp3'))
            
            # ffmpeg 转换
            (
                ffmpeg
                .input(video_path)
                .output(mp3_path, acodec='libmp3lame', ab='192k')
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )
            
            logger.info(f"转换完成: {mp3_path}")
            return mp3_path
            
        except ffmpeg.Error as e:
            logger.error(f"ffmpeg 转换失败: {e.stderr.decode()}")
            raise
        except Exception as e:
            logger.error(f"转换 mp3 失败: {str(e)}")
            raise
    
    def cleanup(self, *file_paths):
        """清理临时文件"""
        for path in file_paths:
            try:
                if path and os.path.exists(path):
                    os.remove(path)
                    logger.info(f"清理临时文件: {path}")
            except Exception as e:
                logger.warning(f"清理文件失败 {path}: {str(e)}")
    
    def process(self, video_url: str) -> str:
        """
        完整流程：下载 + 转换
        
        Args:
            video_url: 视频 URL
            
        Returns:
            mp3 文件路径
        """
        video_path = None
        try:
            video_path = self.download_video(video_url)
            mp3_path = self.convert_to_mp3(video_path)
            return mp3_path
        finally:
            # 清理视频文件（保留 mp3）
            if video_path:
                self.cleanup(video_path)
