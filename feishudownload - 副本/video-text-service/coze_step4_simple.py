import requests
import json
import time


def main(args):
    read_rows_output = args.get("read_rows_output", "{}")
    start_row = int(args.get("start_row", 2))
    service_url = args.get("service_url", "")
    
    print("开始批量处理")
    print("服务地址: " + service_url)
    
    if isinstance(read_rows_output, str):
        output_data = json.loads(read_rows_output)
    else:
        output_data = read_rows_output
    
    video_data_list = output_data.get("data", {}).get("values", [])
    
    if not video_data_list:
        print("警告: 没有数据")
        return {"results": json.dumps([], ensure_ascii=False)}
    
    print("读取到数据行数: " + str(len(video_data_list)))
    
    results = []
    
    for i, video_row in enumerate(video_data_list):
        row_index = start_row + i
        
        video_url = video_row[0] if len(video_row) > 0 else ""
        
        if not video_url or video_url.strip() == "":
            print("第 " + str(row_index) + " 行: 跳过（无URL）")
            results.append({
                "row": row_index,
                "success": False,
                "text": "无视频URL",
                "check": "skip"
            })
            continue
        
        print("处理第 " + str(row_index) + " 行")
        
        try:
            response = requests.post(
                service_url + "/process_video",
                json={
                    "video_url": video_url,
                    "row_index": row_index
                },
                timeout=600
            )
            
            if response.status_code != 200:
                raise Exception("HTTP错误: " + str(response.status_code))
            
            result = response.json()
            
            if result.get("status") == "success":
                data = result.get("data", {})
                results.append({
                    "row": row_index,
                    "success": True,
                    "text": data.get("rewritten_text", ""),
                    "check": data.get("check_result", ""),
                    "original": data.get("original_text", ""),
                    "mp3_url": data.get("mp3_url", "")
                })
                print("成功: " + data.get("check_result", ""))
            else:
                error_msg = result.get("error_message", "未知错误")
                results.append({
                    "row": row_index,
                    "success": False,
                    "text": "错误: " + error_msg,
                    "check": "error"
                })
                print("失败: " + error_msg)
        
        except requests.exceptions.Timeout:
            results.append({
                "row": row_index,
                "success": False,
                "text": "错误: 处理超时",
                "check": "error"
            })
            print("超时")
        
        except requests.exceptions.ConnectionError:
            results.append({
                "row": row_index,
                "success": False,
                "text": "错误: 无法连接服务器",
                "check": "error"
            })
            print("连接失败")
        
        except Exception as e:
            error_msg = str(e)
            results.append({
                "row": row_index,
                "success": False,
                "text": "异常: " + error_msg,
                "check": "error"
            })
            print("异常: " + error_msg)
        
        time.sleep(1)
    
    success_count = sum(1 for r in results if r.get("success"))
    print("处理完成！成功: " + str(success_count) + "/" + str(len(results)))
    
    return {
        "results": json.dumps(results, ensure_ascii=False)
    }
