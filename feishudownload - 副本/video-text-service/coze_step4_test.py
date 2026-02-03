async def main(args):
    import json
    
    read_rows_output = args.get("read_rows_output", "{}")
    start_row = int(args.get("start_row", 2))
    
    print("测试开始")
    
    if isinstance(read_rows_output, str):
        output_data = json.loads(read_rows_output)
    else:
        output_data = read_rows_output
    
    video_data_list = output_data.get("data", {}).get("values", [])
    
    print("读取到行数: " + str(len(video_data_list)))
    
    results = []
    for i, video_row in enumerate(video_data_list):
        row_index = start_row + i
        video_url = video_row[0] if len(video_row) > 0 else ""
        
        results.append({
            "row": row_index,
            "url": video_url,
            "text": "测试文案" + str(row_index),
            "check": "test"
        })
    
    print("生成结果: " + str(len(results)))
    
    return {"results": json.dumps(results, ensure_ascii=False)}
