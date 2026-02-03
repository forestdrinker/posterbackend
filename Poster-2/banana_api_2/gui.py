import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import requests
import os
import threading
import time
import uuid
import logging
import sys
import urllib3
from datetime import datetime
from config_manager import config_manager

# 禁用SSL警告（当使用verify=False时）
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 配置日志记录系统 - 同时输出到文件和控制台
class ConsoleHandler(logging.StreamHandler):
    """自定义日志处理器，输出到控制台"""
    def __init__(self, text_widget):
        super().__init__()
        self.text_widget = text_widget
    
    def emit(self, record):
        try:
            msg = self.format(record)
            # 在主线程中更新GUI
            self.text_widget.after(0, lambda: self._append_text(msg))
        except Exception:
            self.handleError(record)
    
    def _append_text(self, msg):
        self.text_widget.insert(tk.END, msg + '\n')
        self.text_widget.see(tk.END)

# 配置日志
logging.basicConfig(
    filename='image_generator.log',
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    encoding='utf-8'
)

logger = logging.getLogger(__name__)

# 确保img文件夹存在
if not os.path.exists('img'):
    os.makedirs('img')

# 任务状态常量
STATUS_WAITING = '等待中'
STATUS_GENERATING = '生成中'
STATUS_COMPLETED = '已完成'
STATUS_FAILED = '失败'

class ImageGeneratorApp:
    """
    图片生成应用 - 重新设计的简洁版本
    """
    def __init__(self, root):
        self.root = root
        self.root.title('图片生成工具 - Gemini-3-Pro-Image')
        self.root.geometry('900x800')
        self.root.resizable(True, True)
        
        # 设置样式
        style = ttk.Style()
        style.theme_use('clam')
        
        # 创建主框架
        main_frame = ttk.Frame(root, padding='20')
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建左侧输入区域
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        # 1. 参考图片URL输入（对象存储）
        url_frame = ttk.LabelFrame(left_frame, text='1. 参考图片URL（对象存储）', padding='10')
        url_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.url_entry = ttk.Entry(url_frame, width=70)
        self.url_entry.pack(fill=tk.X)
        ttk.Label(url_frame, text='提示：输入参考图片的URL地址（可选）', 
                 font=('Arial', 9), foreground='gray').pack(anchor=tk.W, pady=(5, 0))
        
        # 2. 提示词输入
        prompt_frame = ttk.LabelFrame(left_frame, text='2. 提示词', padding='10')
        prompt_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
        
        self.prompt_text = scrolledtext.ScrolledText(prompt_frame, width=70, height=8, wrap=tk.WORD)
        self.prompt_text.pack(fill=tk.BOTH, expand=True)
        ttk.Label(prompt_frame, text='提示：输入图片生成的文本描述', 
                 font=('Arial', 9), foreground='gray').pack(anchor=tk.W, pady=(5, 0))
        
        # 3. 参数设置
        params_frame = ttk.LabelFrame(left_frame, text='3. 参数设置', padding='10')
        params_frame.pack(fill=tk.X, pady=(0, 15))
        
        # 尺寸选择
        size_label = ttk.Label(params_frame, text='尺寸:')
        size_label.grid(row=0, column=0, padx=(0, 10), pady=5, sticky=tk.W)
        
        self.size_var = tk.StringVar(value='9:16')  # 默认值
        size_combobox = ttk.Combobox(params_frame, textvariable=self.size_var, 
                                     values=['1:1', '2:3', '3:2', '3:4', '4:3', '4:5', '5:4', '9:16', '16:9', '21:9'], 
                                     width=10, state='readonly')
        size_combobox.grid(row=0, column=1, padx=(0, 20), pady=5, sticky=tk.W)
        
        # 分辨率选择
        resolution_label = ttk.Label(params_frame, text='分辨率:')
        resolution_label.grid(row=0, column=2, padx=(0, 10), pady=5, sticky=tk.W)
        
        self.resolution_var = tk.StringVar(value='4K')  # 默认值
        resolution_combobox = ttk.Combobox(params_frame, textvariable=self.resolution_var, 
                                           values=['1K', '2K', '4K'], width=10, state='readonly')
        resolution_combobox.grid(row=0, column=3, padx=(0, 20), pady=5, sticky=tk.W)
        
        # 生成按钮
        self.generate_btn = ttk.Button(left_frame, text='生成图片', command=self.generate_image, width=30)
        self.generate_btn.pack(fill=tk.X, pady=(0, 15))
        
        # 创建右侧控制台和任务列表区域
        right_frame = ttk.Frame(main_frame, width=400)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        right_frame.pack_propagate(False)
        
        # 控制台输出区域
        console_frame = ttk.LabelFrame(right_frame, text='控制台输出（生成进度）', padding='10')
        console_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.console_text = scrolledtext.ScrolledText(console_frame, width=50, height=25, 
                                                      wrap=tk.WORD, state=tk.DISABLED,
                                                      font=('Consolas', 9))
        self.console_text.pack(fill=tk.BOTH, expand=True)
        
        # 配置控制台日志输出
        console_handler = ConsoleHandler(self.console_text)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s', 
                                                     datefmt='%H:%M:%S'))
        logger.addHandler(console_handler)
        
        # 任务列表
        tasks_frame = ttk.LabelFrame(right_frame, text='任务列表', padding='10')
        tasks_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建任务列表（Treeview）
        self.task_tree = ttk.Treeview(tasks_frame, columns=('status', 'progress'), show='tree headings', height=8)
        self.task_tree.heading('#0', text='任务ID')
        self.task_tree.heading('status', text='状态')
        self.task_tree.heading('progress', text='进度')
        
        self.task_tree.column('#0', width=200)
        self.task_tree.column('status', width=80)
        self.task_tree.column('progress', width=80)
        
        scrollbar = ttk.Scrollbar(tasks_frame, orient=tk.VERTICAL, command=self.task_tree.yview)
        self.task_tree.configure(yscroll=scrollbar.set)
        
        self.task_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # API密钥配置（底部）
        api_key_frame = ttk.LabelFrame(main_frame, text='API密钥配置', padding='10')
        api_key_frame.pack(fill=tk.X, pady=(10, 0))
        
        api_key_inner = ttk.Frame(api_key_frame)
        api_key_inner.pack(fill=tk.X)
        
        ttk.Label(api_key_inner, text='API Key:').pack(side=tk.LEFT, padx=(0, 5))
        self.api_key_var = tk.StringVar(value=config_manager.get_api_key())
        api_key_entry = ttk.Entry(api_key_inner, textvariable=self.api_key_var, show='*', width=50)
        api_key_entry.pack(side=tk.LEFT, padx=(0, 10), fill=tk.X, expand=True)
        
        save_key_btn = ttk.Button(api_key_inner, text='保存密钥', command=self.save_api_key)
        save_key_btn.pack(side=tk.LEFT)
        
        # 初始化
        self.print_console("=" * 60)
        self.print_console("图片生成工具已启动")
        self.print_console("=" * 60)
        self.print_console(f"默认参数: 尺寸=9:16, 分辨率=4K")
        self.print_console("")
    
    def print_console(self, message):
        """在控制台输出消息"""
        self.console_text.config(state=tk.NORMAL)
        self.console_text.insert(tk.END, message + '\n')
        self.console_text.see(tk.END)
        self.console_text.config(state=tk.DISABLED)
        # 同时输出到标准输出
        print(message)
    
    def save_api_key(self):
        """保存API密钥"""
        api_key = self.api_key_var.get().strip()
        if config_manager.validate_api_key(api_key):
            config_manager.set_api_key(api_key)
            messagebox.showinfo('成功', 'API密钥已保存')
            self.print_console(f"[配置] API密钥已保存")
        else:
            messagebox.showerror('错误', 'API密钥无效')
            self.print_console(f"[错误] API密钥无效")
    
    def generate_image(self):
        """生成图片"""
        # 获取输入值
        image_url = self.url_entry.get().strip()
        prompt = self.prompt_text.get('1.0', tk.END).strip()
        size = self.size_var.get()
        resolution = self.resolution_var.get()
        
        # 验证输入
        if not prompt:
            messagebox.showerror('错误', '请输入提示词')
            self.print_console("[错误] 提示词不能为空")
            return
        
        # 验证API密钥
        api_key = config_manager.get_api_key()
        if not config_manager.validate_api_key(api_key):
            messagebox.showerror('错误', '请先配置有效的API密钥')
            self.print_console("[错误] API密钥未配置或无效")
            return
        
        # 创建任务（不禁用按钮，允许并发生成）
        task_id = str(uuid.uuid4())[:8]
        self.print_console("")
        self.print_console("=" * 60)
        self.print_console(f"[任务开始] 任务ID: {task_id}")
        self.print_console(f"[参数] 尺寸: {size}, 分辨率: {resolution}")
        if image_url:
            self.print_console(f"[参考图片] {image_url[:50]}...")
        self.print_console(f"[提示词] {prompt[:100]}...")
        self.print_console("")
        
        # 添加到任务列表
        self.task_tree.insert('', tk.END, iid=task_id, text=task_id, 
                             values=(STATUS_WAITING, '0%'))
        
        # 在后台线程中执行（每个任务独立运行，可以并发）
        thread = threading.Thread(target=self._execute_task, 
                                 args=(task_id, prompt, size, resolution, image_url, api_key))
        thread.daemon = True
        thread.start()
    
    def _execute_task(self, task_id, prompt, size, resolution, image_url, api_key):
        """执行任务（后台线程，支持并发）"""
        try:
            # 更新状态（带任务ID前缀）
            self.root.after(0, lambda: self._update_task_status(task_id, STATUS_GENERATING, '10%'))
            self.print_console(f"[{task_id}] 10% - 准备API请求...")
            
            # 构建请求参数
            payload = {
                "model": "gemini-3-pro-image-preview",
                "prompt": prompt,
                "size": size,
                "n": 1,
                "resolution": resolution
            }
            
            # 添加参考图片URL（如果有）
            if image_url:
                payload["image_urls"] = [{"url": image_url}]
                self.print_console(f"[{task_id}] 添加参考图片URL")
            
            # 构建请求头
            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            }
            
            # 获取API URL
            api_url = config_manager.get_api_url()
            
            # 发送请求（带重试机制）
            self.root.after(0, lambda: self._update_task_status(task_id, STATUS_GENERATING, '30%'))
            self.print_console(f"[{task_id}] 30% - 发送API请求...")
            self.print_console(f"[{task_id}] URL: {api_url}")
            
            # API请求重试配置
            api_max_retries = 5
            api_retry_interval = 3
            result = None
            
            for api_retry in range(api_max_retries):
                try:
                    if api_retry > 0:
                        self.print_console(f"[{task_id}] [API重试] 第 {api_retry}/{api_max_retries-1} 次重试...")
                        time.sleep(api_retry_interval)
                    
                    response = requests.post(api_url, json=payload, headers=headers, timeout=60, verify=True)
                    result = response.json()
                    break  # 成功获取响应，跳出重试循环
                    
                except requests.exceptions.SSLError as ssl_err:
                    if api_retry < api_max_retries - 1:
                        self.print_console(f"[{task_id}] [API SSL错误] 重试 {api_retry + 1}/{api_max_retries}...")
                        time.sleep(api_retry_interval)
                        continue
                    else:
                        # 最后一次尝试，禁用SSL验证
                        try:
                            self.print_console(f"[{task_id}] [API最后尝试] 禁用SSL验证...")
                            response = requests.post(api_url, json=payload, headers=headers, timeout=60, verify=False)
                            result = response.json()
                            break
                        except Exception as e:
                            self.print_console(f"[{task_id}] [API最终失败] {str(e)}")
                            raise
                            
                except requests.exceptions.RequestException as req_err:
                    if api_retry < api_max_retries - 1:
                        self.print_console(f"[{task_id}] [API网络错误] 重试 {api_retry + 1}/{api_max_retries}...")
                        time.sleep(api_retry_interval)
                        continue
                    else:
                        self.print_console(f"[{task_id}] [API最终失败] {str(req_err)}")
                        raise
            
            if result is None:
                raise Exception("API请求失败：无法获取响应")
            
            self.print_console(f"[{task_id}] 响应: {result}")
            
            # 处理响应
            if "code" in result and result["code"] == 200:
                api_task_id = result['data'][0]['task_id']
                api_status = result['data'][0].get('status', 'unknown')
                
                self.root.after(0, lambda: self._update_task_status(task_id, STATUS_GENERATING, '50%'))
                self.print_console(f"[{task_id}] 50% - 任务已提交")
                self.print_console(f"[{task_id}] API任务ID: {api_task_id}")
                self.print_console(f"[{task_id}] 状态: {api_status}")
                self.print_console(f"[{task_id}] 开始轮询任务状态...")
                
                # 轮询任务状态并下载
                self._poll_and_download(task_id, api_task_id, api_key)
            else:
                error_msg = result.get('error', {}).get('message', '未知错误')
                self.print_console(f"[{task_id}] [错误] API请求失败: {error_msg}")
                self.root.after(0, lambda: self._update_task_status(task_id, STATUS_FAILED, '0%'))
                
        except Exception as e:
            self.print_console(f"[{task_id}] [异常] {str(e)}")
            logger.exception(f'任务执行异常: {task_id}')
            self.root.after(0, lambda: self._update_task_status(task_id, STATUS_FAILED, '0%'))
    
    def _poll_and_download(self, task_id, api_task_id, api_key):
        """轮询任务状态并自动下载（支持并发，带重试机制）"""
        max_retries = 60  # 增加最大重试次数（最多等待5分钟）
        retry_interval = 5
        query_retry_count = 5  # 增加每次查询的重试次数
        
        for retry in range(max_retries):
            try:
                # 查询任务状态（带重试机制）
                query_url = f"https://api.apimart.ai/v1/tasks/{api_task_id}"
                headers = {
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                }
                
                # 查询任务状态，带重试
                task_details = None
                for query_retry in range(query_retry_count):
                    try:
                        response = requests.get(query_url, headers=headers, timeout=60, verify=True)
                        task_details = response.json()
                        break  # 成功获取，跳出重试循环
                    except requests.exceptions.SSLError as ssl_err:
                        if query_retry < query_retry_count - 1:
                            self.print_console(f"[{task_id}] [查询SSL错误] 重试 {query_retry + 1}/{query_retry_count}...")
                            time.sleep(2)
                            continue
                        else:
                            # 最后一次尝试，禁用SSL验证
                            try:
                                self.print_console(f"[{task_id}] [查询最后尝试] 禁用SSL验证...")
                                response = requests.get(query_url, headers=headers, timeout=60, verify=False)
                                task_details = response.json()
                                break
                            except Exception as e:
                                self.print_console(f"[{task_id}] [查询异常] {str(e)}")
                                task_details = {"error": f"查询失败: {str(e)}"}
                                break
                    except requests.exceptions.RequestException as req_err:
                        if query_retry < query_retry_count - 1:
                            self.print_console(f"[{task_id}] [查询网络错误] 重试 {query_retry + 1}/{query_retry_count}...")
                            time.sleep(2)
                            continue
                        else:
                            self.print_console(f"[{task_id}] [查询异常] {str(req_err)}")
                            task_details = {"error": f"查询失败: {str(req_err)}"}
                            break
                
                if task_details is None:
                    self.print_console(f"[{task_id}] [查询失败] 无法获取任务详情，继续尝试... ({retry + 1}/{max_retries})")
                    time.sleep(retry_interval)
                    continue
                
                if "error" in task_details:
                    error_msg = task_details.get('error', '未知错误')
                    if isinstance(error_msg, dict):
                        error_msg = error_msg.get('message', str(error_msg))
                    self.print_console(f"[{task_id}] [查询失败] {error_msg}，继续尝试... ({retry + 1}/{max_retries})")
                    time.sleep(retry_interval)
                    continue
                
                # 提取任务状态
                if "data" in task_details:
                    data = task_details["data"]
                    api_status = data.get('status', 'unknown')
                    progress = data.get('progress', 0)
                    
                    # 更新进度
                    progress_text = f"{progress}%"
                    self.root.after(0, lambda p=progress_text, tid=task_id: self._update_task_status(tid, STATUS_GENERATING, p))
                    self.print_console(f"[{task_id}] {progress}% - 状态: {api_status}")
                    
                    # 如果任务还在处理中，继续等待
                    if api_status in ['pending', 'submitted', 'processing']:
                        time.sleep(retry_interval)
                        continue
                    
                    # 如果任务完成，提取图片URL并下载
                    elif api_status == 'completed':
                        self.print_console(f"[{task_id}] [完成] 任务已完成，开始下载图片...")
                        
                        # 提取图片URL
                        image_url = None
                        if "result" in data and "images" in data["result"]:
                            images = data["result"]["images"]
                            if isinstance(images, list) and len(images) > 0:
                                image_obj = images[0]
                                if "url" in image_obj:
                                    url_value = image_obj["url"]
                                    # 处理URL可能是列表的情况
                                    if isinstance(url_value, list) and len(url_value) > 0:
                                        image_url = url_value[0]
                                    elif isinstance(url_value, str):
                                        image_url = url_value
                        
                        if image_url:
                            # 下载图片
                            file_path = self._download_image(task_id, image_url)
                            if file_path:
                                # 下载成功，更新状态为已完成
                                self.print_console(f"[{task_id}] [任务完成] 图片已成功保存: {file_path}")
                                self.root.after(0, lambda tid=task_id: self._update_task_status(tid, STATUS_COMPLETED, '100%'))
                                return  # 成功完成，直接返回，不再继续循环
                            else:
                                # 下载失败
                                self.print_console(f"[{task_id}] [失败] 图片下载失败，任务标记为失败")
                                self.root.after(0, lambda tid=task_id: self._update_task_status(tid, STATUS_FAILED, '0%'))
                                return  # 下载失败，返回
                        else:
                            # 无法提取图片URL
                            self.print_console(f"[{task_id}] [错误] 无法提取图片URL，任务标记为失败")
                            self.root.after(0, lambda tid=task_id: self._update_task_status(tid, STATUS_FAILED, '0%'))
                            return  # 无法提取URL，返回
                        
                        # 如果执行到这里，说明有未处理的逻辑，应该不会发生
                        break
                    elif api_status == 'failed':
                        # 任务失败状态
                        self.print_console(f"[{task_id}] [任务失败] API返回失败状态")
                        self.root.after(0, lambda tid=task_id: self._update_task_status(tid, STATUS_FAILED, '0%'))
                        return
                    else:
                        self.print_console(f"[{task_id}] [未知状态] {api_status}，继续等待... ({retry + 1}/{max_retries})")
                        time.sleep(retry_interval)
                        continue
                else:
                    # 没有data字段，继续尝试
                    self.print_console(f"[{task_id}] [数据异常] 响应格式不正确，继续尝试... ({retry + 1}/{max_retries})")
                    time.sleep(retry_interval)
                    continue
                
            except Exception as e:
                error_msg = str(e)
                # 不因为单次异常就放弃，继续尝试
                self.print_console(f"[{task_id}] [查询异常] {error_msg}，继续尝试... ({retry + 1}/{max_retries})")
                time.sleep(retry_interval)
                continue
        
        # 如果所有重试都失败
        if retry >= max_retries - 1:
            self.print_console(f"[{task_id}] [超时] 超过最大重试次数（{max_retries}次），停止轮询")
            self.print_console(f"[{task_id}] [提示] 任务可能仍在处理中，请稍后手动查询任务状态")
            self.root.after(0, lambda tid=task_id: self._update_task_status(tid, STATUS_FAILED, '0%'))
    
    def _download_image(self, task_id, image_url):
        """下载图片到img文件夹"""
        try:
            # 确保img文件夹存在
            img_dir = 'img'
            if not os.path.exists(img_dir):
                os.makedirs(img_dir)
            
            # 生成文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{timestamp}_{task_id}.jpg"
            file_path = os.path.join(img_dir, filename)
            
            # 避免文件名重复
            counter = 1
            while os.path.exists(file_path):
                filename = f"{timestamp}_{task_id}_{counter}.jpg"
                file_path = os.path.join(img_dir, filename)
                counter += 1
            
            # 重试配置
            max_retries = 5
            retry_interval = 3  # 秒
            
            for retry in range(max_retries):
                try:
                    if retry > 0:
                        self.print_console(f"[{task_id}] [重试] 第 {retry}/{max_retries-1} 次重试下载...")
                        time.sleep(retry_interval)
                    else:
                        self.print_console(f"[{task_id}] [下载] {image_url[:50]}...")
                    
                    # 发送下载请求，增加超时时间
                    response = requests.get(image_url, timeout=120, verify=True)
                    response.raise_for_status()
                    
                    # 保存图片
                    with open(file_path, 'wb') as f:
                        f.write(response.content)
                    
                    # 只在第一次成功时打印，避免重复打印
                    if retry == 0:
                        self.print_console(f"[{task_id}] [下载成功] 图片已保存: {file_path}")
                    return file_path
                    
                except requests.exceptions.SSLError as e:
                    error_msg = str(e)
                    self.print_console(f"[{task_id}] [下载失败] SSL错误: {error_msg}")
                    if retry < max_retries - 1:
                        self.print_console(f"[{task_id}] [等待] {retry_interval}秒后重试...")
                        continue
                    else:
                        # 最后一次尝试，禁用SSL验证（不推荐，但作为最后手段）
                        try:
                            self.print_console(f"[{task_id}] [最后尝试] 禁用SSL验证重试...")
                            import urllib3
                            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
                            response = requests.get(image_url, timeout=120, verify=False)
                            response.raise_for_status()
                            with open(file_path, 'wb') as f:
                                f.write(response.content)
                            self.print_console(f"[{task_id}] [下载成功] 图片已保存（禁用SSL验证）: {file_path}")
                            return file_path
                        except Exception as e2:
                            self.print_console(f"[{task_id}] [最终失败] {str(e2)}")
                            logger.exception(f'图片下载最终失败: {image_url}')
                            return None
                            
                except requests.exceptions.RequestException as e:
                    error_msg = str(e)
                    self.print_console(f"[{task_id}] [下载失败] 网络错误: {error_msg}")
                    if retry < max_retries - 1:
                        self.print_console(f"[{task_id}] [等待] {retry_interval}秒后重试...")
                        continue
                    else:
                        self.print_console(f"[{task_id}] [最终失败] 超过最大重试次数")
                        logger.exception(f'图片下载最终失败: {image_url}')
                        return None
                        
                except Exception as e:
                    error_msg = str(e)
                    self.print_console(f"[{task_id}] [下载失败] 未知错误: {error_msg}")
                    if retry < max_retries - 1:
                        self.print_console(f"[{task_id}] [等待] {retry_interval}秒后重试...")
                        continue
                    else:
                        self.print_console(f"[{task_id}] [最终失败] 超过最大重试次数")
                        logger.exception(f'图片下载最终失败: {image_url}')
                        return None
            
            return None
            
        except Exception as e:
            self.print_console(f"[{task_id}] [异常] {str(e)}")
            logger.exception(f'图片下载异常: {image_url}')
            return None
    
    def _update_task_status(self, task_id, status, progress):
        """更新任务状态（GUI线程安全）"""
        try:
            if self.task_tree.exists(task_id):
                self.task_tree.item(task_id, values=(status, progress))
        except Exception as e:
            logger.error(f'更新任务状态失败: {e}')

if __name__ == '__main__':
    root = tk.Tk()
    app = ImageGeneratorApp(root)
    root.mainloop()
