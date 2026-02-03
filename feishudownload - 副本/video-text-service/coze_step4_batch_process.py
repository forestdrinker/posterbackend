# Coze 工作流 - 步骤 4：批量处理视频
# 适配 read_rows 节点

import requests
import json
import time


def main(args):
    # 输入参数：
    # - read_rows_output: read_rows 节点的输出
    # - start_row: 起始行号（通常是 2）
    # - service_url: 处理服务地址（如 http://localhost:8000）
    
    # ========== 1. 解析输入参数 ==========
    read_rows_output = args.get("read_rows_output", "{}")
    start_row = int(args.get("start_row", 2))
    service_url = args.get("service_url", "")
    
    print(f"开始批量处理，起始行: {start_row}")
    print(f"服务地址: {service_url}")
    
    # ========== 2. 解析 read_rows 返回的数据 ==========
    if isinstance(read_rows_output, str):
        output_data = json.loads(read_rows_output)
    else:
        output_data = read_rows_output
    
    # 提取视频数据数组
    video_data_list = output_data.get("data", {}).get("values", [])
    
    if not video_data_list:
        print("警告: 没有读取到任何数据")
        return {"results": json.dumps([], ensure_ascii=False)}
    
    print(f"读取到 {len(video_data_list)} 行数据")
    
    # ========== 3. 批量处理每个视频 ==========
    results = []
    
    for i, video_row in enumerate(video_data_list):
        # 计算实际行号（关键！）
        row_index = start_row + i
        
        # 提取视频 URL（假设在第一列）
        video_url = video_row[0] if len(video_row) > 0 else ""
        
        # 跳过空 URL
        if not video_url or video_url.strip() == "":
            print(f"第 {row_index} 行: 跳过（无视频URL）")
            results.append({
                "row": row_index,
                "success": False,
                "text": "无视频URL",
                "check": "skip"
            })
            continue
        
        print(f"第 {row_index} 行: 处理 {video_url[:50]}...")
        
        try:
            # 调用后端处理服务
            response = requests.post(
                f"{service_url}/process_video",
                json={
                    "video_url": video_url,
                    "row_index": row_index
                },
                timeout=600
            )
            
            # 检查 HTTP 状态
            if response.status_code != 200:
                raise Exception(f"HTTP {response.status_code}: {response.text}")
            
            result = response.json()
            
            # ========== 4. 处理返回结果 ==========
            if result.get("status") == "success":
                # 处理成功
                data = result.get("data", {})
                results.append({
                    "row": row_index,
                    "success": True,
                    "text": data.get("rewritten_text", ""),
                    "check": data.get("check_result", ""),
                    "original": data.get("original_text", ""),
                    "mp3_url": data.get("mp3_url", "")
                })
                print(f"  ✅ 成功: {data.get('check_result')}")
            else:
                # 处理失败
                error_msg = result.get("error_message", "未知错误")
                results.append({
                    "row": row_index,
                    "success": False,
                    "text": f"错误: {error_msg}",
                    "check": "error"
                })
                print(f"  ❌ 失败: {error_msg}")
        
        except requests.exceptions.Timeout:
            # 超时
            error_msg = "处理超时（超过10分钟）"
            results.append({
                "row": row_index,
                "success": False,
                "text": f"错误: {error_msg}",
                "check": "error"
            })
            print(f"  ❌ 超时")
        
        except requests.exceptions.ConnectionError:
            # 连接失败
            error_msg = "无法连接到服务器"
            results.append({
                "row": row_index,
                "success": False,
                "text": f"错误: {error_msg}",
                "check": "error"
            })
            print(f"  ❌ 连接失败")
        
        except Exception as e:
            # 其他异常
            error_msg = str(e)
            results.append({
                "row": row_index,
                "success": False,
                "text": f"异常: {error_msg}",
                "check": "error"
            })
            print(f"  ❌ 异常: {error_msg}")
        
        # 避免请求过快
        time.sleep(1)
    
    # ========== 5. 返回结果 ==========
    success_count = sum(1 for r in results if r.get("success"))
    print(f"\n处理完成！成功: {success_count}/{len(results)}")
    
    return {
        "results": json.dumps(results, ensure_ascii=False)
    }
