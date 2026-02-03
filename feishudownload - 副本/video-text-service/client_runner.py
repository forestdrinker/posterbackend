"""
视频文案重构处理中心 (New Logic)
完全基于豆包 API 实现，移除冗余的下载与 ASR 步骤
"""
import os
import time
import requests
import json
import csv
from datetime import datetime
from config import config
from modules.volcengine_client import volcengine_client
from modules.deepseek_client import deepseek_client
from utils.logger import logger

# 文件配置
OUTPUT_FILE = "output_results_v2.csv"

def init_csv():
    if not os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(['Row Index', 'Video URL', 'Raw Transcript', 'Rewritten Text', 'Status', 'Timestamp'])

def save_to_csv(row_data):
    try:
        with open(OUTPUT_FILE, 'a', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(row_data)
        logger.info(f"结果已持久化至 {OUTPUT_FILE}")
    except Exception as e:
        logger.error(f"CSV 写入失败: {e}")

def run_coze_workflow():
    """从 Coze 获取数据任务"""
    url = "https://api.coze.cn/v1/workflow/run"
    headers = {
        "Authorization": f"Bearer {config.COZE_API_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "workflow_id": config.COZE_WORKFLOW_ID,
        "parameters": {
            "spreadsheet_token": config.COZE_SPREADSHEET_TOKEN,
            "sheet_id": config.COZE_SHEET_ID,
            "start_row": config.COZE_START_ROW,
            "num_row": config.COZE_NUM_ROW
        },
        "is_async": False 
    }
    
    logger.info("📡 正在从 Coze 平台同步待处理行...")
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        result = response.json()
        if result.get("code") != 0:
            logger.error(f"Coze 同步失败: {result}")
            return None
        return result.get("data", "")
    except Exception as e:
        logger.error(f"Coze 通信异常: {e}")
        return None

def process_item(video_url, row_index):
    """单条视频处理流水线：豆包 API (识别) -> DeepSeek (仿写)"""
    logger.info(f"--- 正在处理第 {row_index} 行 ---")
    logger.info(f"目标链接: {video_url}")
    
    transcript = ""
    rewritten = ""
    status = "Failed"
    
    try:
        # 第一步：调用豆包 API 直接提取 (核心重构点)
        transcript = volcengine_client.transcribe(video_url)
        if not transcript:
            raise ValueError("豆包 API 未能提取到有效文案")

        # 第二步：调用 DeepSeek 仿写 (可选，根据业务需要)
        logger.info("✍️ 正在进行文案仿写...")
        rewritten = deepseek_client.rewrite(transcript)
        
        status = "Success"
        logger.info(f"✨ 处理成功!")
        
    except Exception as e:
        logger.error(f"❌ 处理中断: {str(e)}")
        status = f"Error: {str(e)}"
    
    finally:
        # 保存结果
        save_to_csv([
            row_index, 
            video_url, 
            transcript, 
            rewritten, 
            status, 
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ])

def main():
    logger.info("🌟 启动豆包 API 核心重构版 Runner")
    init_csv()
    
    # 获取任务列表
    raw_data = run_coze_workflow()
    if not raw_data: return

    # 数据解析 (支持简单 JSON 和 复杂嵌套)
    try:
        if isinstance(raw_data, str): data = json.loads(raw_data)
        else: data = raw_data
        
        # 提取 rows
        rows = data.get("rows") or data.get("values") or data
        if not isinstance(rows, list):
            logger.error("解析到的数据格式不正确")
            return
            
        logger.info(f"发现 {len(rows)} 条待处理任务")
        
        # 逐行处理
        for i, row in enumerate(rows):
            current_row = config.COZE_START_ROW + i
            # 提取 URL (支持飞书超链接对象或纯字符串)
            url = ""
            try:
                if isinstance(row, list) and row:
                    cell = row[0]
                    if isinstance(cell, dict): url = cell.get("link") or cell.get("text")
                    elif isinstance(cell, str): url = cell
                elif isinstance(row, dict):
                    url = row.get("url") or row.get("链接")
            except: pass
            
            if url: process_item(url, current_row)
            else: logger.warning(f"第 {current_row} 行未发现有效链接，已跳过")

    except Exception as e:
        logger.error(f"主运行循环崩溃: {e}")

if __name__ == "__main__":
    main()
