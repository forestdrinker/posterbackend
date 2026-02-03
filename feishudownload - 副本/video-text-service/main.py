"""
视频转文案处理服务 - 主入口
"""
from flask import Flask, request, jsonify
from flask_cors import CORS
import traceback

from config import config
from utils.logger import logger
from modules.video_processor import VideoProcessor
from utils.file_upload import uploader
from modules.asr_client import asr_client
from modules.deepseek_client import deepseek_client
from modules.quality_check import quality_check_client
from modules.feishu_client import feishu_client
from modules.volcengine_client import volcengine_client


app = Flask(__name__)
CORS(app)  # 允许跨域

video_processor = VideoProcessor()


@app.route('/health', methods=['GET'])
def health():
    """健康检查"""
    return jsonify({"status": "ok"})


@app.route('/process_video', methods=['POST'])
def process_video():
    """
    处理视频：下载 → 转 mp3 → ASR → 仿写 → 质检
    
    请求示例:
    {
        "video_url": "https://example.com/video.mp4",
        "row_index": 5,
        "start_row": 2
    }
    
    响应示例:
    {
        "status": "success",
        "row_index": 5,
        "data": {
            "original_text": "识别的原文",
            "rewritten_text": "仿写后的文案",
            "check_result": "pass",
            "mp3_url": "https://static.example.com/audio/xxx.mp3"
        }
    }
    """
    mp3_path = None
    
    try:
        # 解析请求
        data = request.get_json()
        video_url = data.get('video_url')
        row_index = data.get('row_index')
        spreadsheet_token = data.get('spreadsheet_token')
        sheet_id = data.get('sheet_id')
        
        if not video_url:
            return jsonify({"status": "error", "error_message": "缺少 video_url 参数"}), 400
        
        logger.info(f"开始处理视频 [row={row_index}]: {video_url}")
        
        original_text = ""
        mp3_url = ""
        mp3_path = None
        
        # 核心逻辑：豆包 API 优先 (无需本地资源)
        try:
            logger.info("步骤 1: 尝试豆包多模态提取 (直接使用 URL)")
            original_text = volcengine_client.transcribe(video_url)
        except Exception as ve:
            logger.warning(f"豆包直接识别失败: {ve}, 启动降级方案 (下载识别)")
            
            # 降级方案：下载 -> 转码 -> ASR
            logger.info("步骤 1(降级): 下载视频并转 mp3")
            mp3_path = video_processor.process(video_url)
            logger.info("步骤 2(降级): 上传 mp3")
            mp3_url = uploader.upload(mp3_path)
            logger.info("步骤 3(降级): ASR 语音识别")
            original_text = asr_client.transcribe(mp3_url)
        
        if not original_text:
            raise ValueError("未能获取到任何文案内容")

        # 4. DeepSeek 文案仿写
        logger.info("步骤 4: 文案仿写")
        rewritten_text = deepseek_client.rewrite(original_text)
        
        # 5. 质检
        logger.info("步骤 5: 质检")
        check_result = quality_check_client.check(rewritten_text)
        
        # 6. 写回飞书表格
        write_success = False
        if spreadsheet_token:
            logger.info("步骤 6: 写回飞书表格")
            write_success = feishu_client.write_cell(
                spreadsheet_token=spreadsheet_token,
                sheet_id=sheet_id,
                row_index=row_index,
                text=rewritten_text,
                check_result=check_result
            )

        # 返回结果
        result = {
            "status": "success",
            "row_index": row_index,
            "data": {
                "original_text": original_text,
                "rewritten_text": rewritten_text,
                "check_result": check_result,
                "mp3_url": mp3_url,
                "write_back": "success" if write_success else "skipped"
            }
        }
        
        logger.info(f"处理完成 [row={row_index}]")
        return jsonify(result)

        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"处理失败 [row={row_index}]: {error_msg}")
        logger.error(traceback.format_exc())
        
        return jsonify({
            "status": "error",
            "row_index": row_index,
            "error_message": error_msg
        }), 500
        
    finally:
        # 清理临时文件
        if mp3_path:
            video_processor.cleanup(mp3_path)



import threading
import json

@app.route('/process_batch', methods=['POST'])
def process_batch():
    """
    批量处理视频 (完全替代 Coze Code 节点)
    
    请求参数: Coze read_rows 的原始输出 + 基础参数
    """
    try:
        data = request.get_json()
        
        # 1. 提取参数
        read_rows_raw = data.get('read_rows_output', {})
        # 兼容: 如果没有 read_rows_output，可能是直接把整个 read_rows 对象传过来了
        if not read_rows_raw or (isinstance(read_rows_raw, dict) and not read_rows_raw):
             # 尝试直接从 data 获取 valueRange (防止包裹层级不同)
             if 'valueRange' in data:
                 read_rows_raw = data

        start_row = int(data.get('start_row', 2))
        spreadsheet_token = data.get('spreadsheet_token', '')
        sheet_id = data.get('sheet_id', '')

        # 2. 解析数据 (逻辑复刻 JS 里的 Robust 逻辑)
        video_list = []
        
        try:
            # 如果是 string，先解析
            if isinstance(read_rows_raw, str):
                read_rows_raw = json.loads(read_rows_raw)
                
            # 查找 valuesJsonString
            raw_obj = read_rows_raw
            if 'valueRange' in raw_obj and 'valuesJsonString' in raw_obj['valueRange']:
                video_list = json.loads(raw_obj['valueRange']['valuesJsonString'])
            elif 'data' in raw_obj and 'valueRange' in raw_obj['data'] and 'valuesJsonString' in raw_obj['data']['valueRange']:
                video_list = json.loads(raw_obj['data']['valueRange']['valuesJsonString'])
            elif 'valuesJsonString' in raw_obj:
                video_list = json.loads(raw_obj['valuesJsonString'])
            elif 'values' in raw_obj:
                video_list = raw_obj['values']
                
        except Exception as e:
            logger.error(f"解析 read_rows 数据失败: {e}")
            return jsonify({"status": "error", "message": "数据解析失败: " + str(e)}), 400

        if not video_list:
             return jsonify({"status": "warning", "message": "未解析到视频数据", "count": 0})

        logger.info(f"收到批量处理请求，共 {len(video_list)} 个任务")

        # 3. 异步后台处理
        def run_batch_job():
            logger.info(">>> 开始后台批量处理任务")
            # 创建新的上下文或实例（如果在线程中需要）
            
            for i, row_data in enumerate(video_list):
                row_index = start_row + i
                
                # 提取 URL
                video_url = ""
                try:
                    first_cell = row_data[0] if row_data else None
                    if isinstance(first_cell, str):
                        video_url = first_cell
                    elif isinstance(first_cell, dict) and 'link' in first_cell:
                        video_url = first_cell['link']
                    elif isinstance(first_cell, list) and first_cell and 'link' in first_cell[0]:
                        video_url = first_cell[0]['link']
                except:
                    pass
                
                if not video_url:
                    continue
                
                # 核心处理逻辑：豆拿优先
                try:
                    logger.info(f"[Row {row_index}] 开始处理: {video_url}")
                    
                    original_text = ""
                    try:
                        original_text = volcengine_client.transcribe(video_url)
                    except Exception as ve:
                        logger.warning(f"[Row {row_index}] 豆包直接识别失败: {ve}, 启动降级")
                        mp3_path = video_processor.process(video_url)
                        mp3_url = uploader.upload(mp3_path)
                        original_text = asr_client.transcribe(mp3_url)
                        if mp3_path: video_processor.cleanup(mp3_path)

                    if not original_text: continue
                    
                    rewritten_text = deepseek_client.rewrite(original_text)
                    check_result = quality_check_client.check(rewritten_text)
                    
                    if spreadsheet_token:
                        feishu_client.write_cell(spreadsheet_token, sheet_id, row_index, rewritten_text, check_result)
                    
                except Exception as e:
                    logger.error(f"[Row {row_index}] 处理失败: {e}")


            logger.info("<<< 批量处理所有任务完成")

        # 启动后台线程
        thread = threading.Thread(target=run_batch_job)
        thread.start()

        return jsonify({
            "status": "success",
            "message": "任务已接收，将在后台处理",
            "task_count": len(video_list)
        })

    except Exception as e:
        logger.error(f"批量接口异常: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


if __name__ == '__main__':
    logger.info(f"启动服务: {config.HOST}:{config.PORT}")
    logger.info(f"阿里百炼 API Key: {config.ALIYUN_API_KEY[:10]}...")
    
    # 检查必要配置
    warnings = []
    if not config.DEEPSEEK_API_URL:
        warnings.append("⚠️  未配置 DEEPSEEK_API_URL，请联系胡超")
    if not config.QUALITY_CHECK_API_URL:
        warnings.append("⚠️  未配置 QUALITY_CHECK_API_URL，请联系宇德")
    if not config.STATIC_UPLOAD_URL:
        warnings.append("⚠️  未配置 STATIC_UPLOAD_URL，请联系宇德")
    if not config.LARK_APP_ID or not config.LARK_APP_SECRET:
        warnings.append("⚠️  未配置 飞书 App ID/Secret，无法写回表格")
    
    if warnings:
        for w in warnings:
            logger.warning(w)
    
    app.run(
        host=config.HOST,
        port=config.PORT,
        debug=config.DEBUG
    )
