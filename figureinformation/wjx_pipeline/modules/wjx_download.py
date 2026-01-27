"""
Selenium 下载模块：登录问卷星并下载答卷 Excel 和附件压缩包
"""
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

from .utils import setup_logger, Config, handle_exceptions
from .wait_download import wait_for_download_complete


logger = setup_logger('wjx_download')


class WJXDownloader:
    """问卷星下载器"""
    
    def __init__(self, config=None):
        self.config = config or Config()
        self.driver = None
        self.wait = None
    
    def _setup_driver(self):
        """配置 Chrome WebDriver"""
        logger.info("初始化 Chrome WebDriver")
        
        options = webdriver.ChromeOptions()
        
        # 下载配置
        prefs = {
            "download.default_directory": str(self.config.DOWNLOAD_DIR.absolute()),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True
        }
        options.add_experimental_option("prefs", prefs)
        
        # 其他配置
        if self.config.HEADLESS:
            options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        
        # 使用 webdriver-manager 自动管理 ChromeDriver
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)
        self.driver.set_page_load_timeout(self.config.PAGE_TIMEOUT)
        
        self.wait = WebDriverWait(self.driver, self.config.PAGE_TIMEOUT)
        
        logger.info("WebDriver 初始化完成")
    
    @handle_exceptions(logger)
    def login(self):
        """登录问卷星"""
        logger.info(f"开始登录问卷星，URL: {self.config.LOGIN_URL}")
        
        self.driver.get(self.config.LOGIN_URL)
        
        try:
            # 等待并填写用户名
            username_input = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, self.config.SELECTOR_USERNAME))
            )
            username_input.clear()
            username_input.send_keys(self.config.WJX_USERNAME)
            logger.debug(f"已填写用户名: {self.config.WJX_USERNAME}")
            
            # 填写密码
            password_input = self.driver.find_element(By.CSS_SELECTOR, self.config.SELECTOR_PASSWORD)
            password_input.clear()
            password_input.send_keys(self.config.WJX_PASSWORD)
            logger.debug("已填写密码")
            
            # 点击登录按钮
            login_btn = self.driver.find_element(By.CSS_SELECTOR, self.config.SELECTOR_LOGIN_BTN)
            login_btn.click()
            logger.info("已点击登录按钮")
            
            # 等待登录完成（这里可能需要处理验证码）
            time.sleep(5)  # 给验证码处理预留时间
            
            # 检查是否登录成功（根据实际页面调整）
            current_url = self.driver.current_url
            if 'login' in current_url.lower():
                logger.warning("可能遇到验证码或登录失败，请人工处理")
                input("如遇验证码，请在浏览器中手动完成，然后按 Enter 继续...")
            
            logger.info("登录成功")
            
        except TimeoutException:
            logger.error("登录页面元素加载超时")
            raise
        except Exception as e:
            logger.error(f"登录失败: {e}")
            raise
    
    @handle_exceptions(logger)
    def navigate_to_survey(self):
        """进入问卷后台"""
        survey_url = self.config.get_survey_url()
        logger.info(f"进入问卷后台: {survey_url}")
        
        self.driver.get(survey_url)
        time.sleep(3)  # 等待页面加载
        
        logger.info("已进入问卷后台")
    
    @handle_exceptions(logger)
    def download_excel(self):
        """下载答卷 Excel"""
        logger.info("开始下载答卷 Excel")
        
        try:
            # 定位下载按钮（使用 XPath）
            download_btn = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, self.config.SELECTOR_DOWNLOAD_EXCEL))
            )
            
            # 清空下载目录之前的文件（可选）
            # self._clear_download_dir()
            
            # 点击下载
            download_btn.click()
            logger.info("已点击下载 Excel 按钮")
            
            # 等待下载完成
            downloaded_file = wait_for_download_complete(
                self.config.DOWNLOAD_DIR,
                timeout=self.config.DOWNLOAD_TIMEOUT
            )
            
            logger.info(f"Excel 下载完成: {downloaded_file.name}")
            return downloaded_file
            
        except TimeoutException:
            logger.error("下载 Excel 按钮未找到或不可点击")
            raise
        except Exception as e:
            logger.error(f"下载 Excel 失败: {e}")
            raise
    
    @handle_exceptions(logger)
    def download_attachments(self):
        """下载附件压缩包"""
        logger.info("开始下载附件压缩包")
        
        try:
            # 定位下载按钮
            download_btn = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, self.config.SELECTOR_DOWNLOAD_ATTACH))
            )
            
            # 点击下载
            download_btn.click()
            logger.info("已点击下载附件按钮")
            
            # 等待下载完成
            downloaded_file = wait_for_download_complete(
                self.config.DOWNLOAD_DIR,
                timeout=self.config.DOWNLOAD_TIMEOUT
            )
            
            logger.info(f"附件下载完成: {downloaded_file.name}")
            return downloaded_file
            
        except TimeoutException:
            logger.error("下载附件按钮未找到或不可点击")
            raise
        except Exception as e:
            logger.error(f"下载附件失败: {e}")
            raise
    
    def _clear_download_dir(self):
        """清空下载目录（可选）"""
        for file in self.config.DOWNLOAD_DIR.glob('*'):
            if file.is_file():
                file.unlink()
        logger.debug("已清空下载目录")
    
    def close(self):
        """关闭浏览器"""
        if self.driver:
            self.driver.quit()
            logger.info("已关闭浏览器")
    
    def __enter__(self):
        """上下文管理器"""
        self._setup_driver()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器"""
        self.close()


@handle_exceptions(logger)
def download_all():
    """一键下载所有内容"""
    config = Config()
    config.validate()
    
    logger.info("=" * 60)
    logger.info("开始问卷星自动下载流程")
    logger.info("=" * 60)
    
    with WJXDownloader(config) as downloader:
        # 登录
        downloader.login()
        
        # 进入问卷后台
        downloader.navigate_to_survey()
        
        # 下载 Excel
        excel_file = downloader.download_excel()
        
        # 下载附件
        attach_file = downloader.download_attachments()
        
        logger.info("=" * 60)
        logger.info("下载完成")
        logger.info(f"Excel 文件: {excel_file}")
        logger.info(f"附件文件: {attach_file}")
        logger.info("=" * 60)
        
        return excel_file, attach_file


if __name__ == '__main__':
    # 测试
    try:
        download_all()
    except Exception as e:
        logger.error(f"下载流程失败: {e}")
