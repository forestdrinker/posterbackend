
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
        if not read_rows_raw and 'valueRange' in data:
            read_rows_raw = data
            
        start_row = int(data.get('start_row', 2))
        spreadsheet_token = data.get('spreadsheet_token', '')
        sheet_id = data.get('sheet_id', '')

        # 2. 解析数据 (逻辑复刻 JS 里的 Robust 逻辑)
        video_list = []
        
        # 尝试多种路径解析
        try:
            if isinstance(read_rows_raw, str):
                read_rows_raw = json.loads(read_rows_raw)
                
            if 'valueRange' in read_rows_raw and 'valuesJsonString' in read_rows_raw['valueRange']:
                video_list = json.loads(read_rows_raw['valueRange']['valuesJsonString'])
            elif 'valuesJsonString' in read_rows_raw:
                video_list = json.loads(read_rows_raw['valuesJsonString'])
            elif 'values' in read_rows_raw:
                video_list = read_rows_raw['values']
                
        except Exception as e:
            logger.error(f"解析 read_rows 数据失败: {e}")
            return jsonify({"status": "error", "message": "数据解析失败"}), 400

        if not video_list:
             return jsonify({"status": "warning", "message": "未找到视频数据", "count": 0})

        logger.info(f"收到批量处理请求，共 {len(video_list)} 个任务")

        # 3. 异步后台处理 (避免 Coze 超时)
        def run_batch_job():
            logger.info(">>> 开始后台批量处理任务")
            for i, row_data in enumerate(video_list):
                row_index = start_row + i
                
                # 提取 URL
                video_url = ""
                first_cell = row_data[0] if row_data else None
                if isinstance(first_cell, str):
                    video_url = first_cell
                elif isinstance(first_cell, dict) and 'link' in first_cell:
                    video_url = first_cell['link']
                elif isinstance(first_cell, list) and first_cell and 'link' in first_cell[0]:
                    video_url = first_cell[0]['link']
                
                if not video_url:
                    logger.info(f"[Row {row_index}] URL为空，跳过")
                    continue
                
                # 调用处理逻辑 (这里为了简单，直接调用内部函数，或构造请求)
                # 复用 process_video 的逻辑有点麻烦，不如直接实例化 VideoProcessor 等
                # 但为了代码复用，我们可以模拟一次请求或者把逻辑抽离。
                # 简单起见，我们在这里直接调用 process_single_video_logic (需要把 logic 抽离出来)
                # 或者：直接调用 HTTP (如果是本机)
                
                # 更好的方式：把 process_video 的核心逻辑抽成一个函数 `process_video_core`
                # 这里我们简单一点，直接在该线程里跑核心逻辑，不走 HTTP，保留核心步骤
                
                try:
                    logger.info(f"[Row {row_index}] 开始处理: {video_url}")
                    mp3_path = video_processor.process(video_url)
                    mp3_url = uploader.upload(mp3_path)
                    original_text = asr_client.transcribe(mp3_url)
                    rewritten_text = deepseek_client.rewrite(original_text)
                    check_result = quality_check_client.check(rewritten_text)
                    
                    # 写回
                    if spreadsheet_token:
                        feishu_client.write_cell(spreadsheet_token, sheet_id, row_index, rewritten_text, check_result)
                    
                    video_processor.cleanup(mp3_path)
                    
                except Exception as e:
                    logger.error(f"[Row {row_index}] 处理失败: {e}")

            logger.info("<<< 批量处理所有任务完成")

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
