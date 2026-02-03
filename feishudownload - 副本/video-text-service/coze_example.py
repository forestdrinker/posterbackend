"""
Coze 工作流代码节点示例
"""
import requests
import json


def process_videos_batch(video_data_list, start_row):
    """
    批量处理视频
    
    Args:
        video_data_list: 视频数据列表，格式: [{"url": "...", ...}, ...]
        start_row: 起始行号（从 Excel 读取的起始行）
    
    Returns:
        处理结果列表
    """
    
    # 你的服务器地址（部署后填写）
    SERVICE_URL = "http://your-server-ip:8000/process_video"
    
    results = []
    
    for i, video_data in enumerate(video_data_list):
        # 计算实际行号
        row_index = start_row + i
        
        video_url = video_data.get("url") or video_data.get("video_url")
        
        print(f"处理第 {row_index} 行: {video_url}")
        
        try:
            # 调用处理服务
            response = requests.post(
                SERVICE_URL,
                json={
                    "video_url": video_url,
                    "row_index": row_index
                },
                timeout=600  # 10 分钟超时
            )
            
            result = response.json()
            
            if result["status"] == "success":
                # 提取数据用于写回 Excel
                data = result["data"]
                results.append({
                    "row_index": row_index,
                    "original_text": data["original_text"],
                    "rewritten_text": data["rewritten_text"],
                    "check_result": data["check_result"],
                    "mp3_url": data["mp3_url"]
                })
                print(f"  ✅ 成功: {data['check_result']}")
            else:
                results.append({
                    "row_index": row_index,
                    "error": result.get("error_message", "未知错误")
                })
                print(f"  ❌ 失败: {result.get('error_message')}")
                
        except Exception as e:
            results.append({
                "row_index": row_index,
                "error": str(e)
            })
            print(f"  ❌ 异常: {str(e)}")
    
    return results


def write_back_to_excel(results):
    """
    写回飞书电子表格
    
    这里需要循环调用飞书"写入范围"插件
    """
    for result in results:
        row_index = result["row_index"]
        
        if "error" in result:
            # 写入错误信息
            # 使用"写入范围"插件，Range 设置为 f"C{row_index}:D{row_index}"
            # 值为: [[result["error"], ""]]
            pass
        else:
            # 写入正常结果
            # Range: f"C{row_index}:D{row_index}"
            # 值为: [[result["rewritten_text"], result["check_result"]]]
            pass


# ========== Coze 工作流中的使用 ==========

# 1. 读取电子表格
# 使用"读取范围"插件，例如读取 A2:B100
# 得到 video_urls_json

# 2. 解析 JSON
video_data_list = json.loads(video_urls_json)
start_row = 2  # Excel 起始行号

# 3. 批量处理
results = process_videos_batch(video_data_list, start_row)

# 4. 写回电子表格
for result in results:
    row_index = result["row_index"]
    
    # 构造 Range 字符串
    range_str = f"C{row_index}:D{row_index}"
    
    if "error" in result:
        # 错误情况
        values = [[result["error"], "error"]]
    else:
        # 正常情况
        values = [[result["rewritten_text"], result["check_result"]]]
    
    # 调用"写入范围"插件
    # - spreadsheet_token: 你的表格 token
    # - sheet_id: 你的 sheet id
    # - range: range_str
    # - values: values
    print(f"写入行 {row_index}: {range_str}")
