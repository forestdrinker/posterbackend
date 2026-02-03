# Coze 工作流快速参考

## 核心代码（复制粘贴）

### 📥 读取飞书表格

**节点**：飞书电子表格 - 读取范围

```yaml
range: A{{start_row}}:B{{end_row}}
返回格式: JSON
```

---

### 🔄 批量处理视频

**节点**：代码（Python）

```python
import requests
import json

def main(args):
    video_data_json = args.get("video_data_json")
    start_row = int(args.get("start_row", 2))
    service_url = args.get("service_url")
    
    video_data_list = json.loads(video_data_json)
    results = []
    
    for i, video_row in enumerate(video_data_list):
        row_index = start_row + i  # 关键：计算实际行号
        video_url = video_row[0]
        
        try:
            response = requests.post(
                f"{service_url}/process_video",
                json={"video_url": video_url, "row_index": row_index},
                timeout=600
            )
            result = response.json()
            
            if result["status"] == "success":
                data = result["data"]
                results.append({
                    "row": row_index,
                    "text": data["rewritten_text"],
                    "check": data["check_result"]
                })
            else:
                results.append({
                    "row": row_index,
                    "text": f"错误: {result['error_message']}",
                    "check": "error"
                })
        except Exception as e:
            results.append({
                "row": row_index,
                "text": f"异常: {str(e)}",
                "check": "error"
            })
    
    return {"results": json.dumps(results, ensure_ascii=False)}
```

---

### 📤 写回飞书表格

**方法1 - 循环写入**：

在循环节点中，对 `results` 中的每一项：

```yaml
节点: 飞书电子表格 - 写入范围
range: C{{item.row}}:D{{item.row}}
values: [[{{item.text}}, {{item.check}}]]
```

**方法2 - 代码节点**：

```python
import json

def main(args):
    results_json = args.get("results_json")
    results = json.loads(results_json)
    
    # 返回给下游节点逐个写入
    return {
        "tasks": [
            {
                "range": f"C{r['row']}:D{r['row']}",
                "values": [[r["text"], r["check"]]]
            }
            for r in results
        ]
    }
```

---

## 关键配置

### 服务地址

```python
# 本地测试
service_url = "http://localhost:8000"

# 服务器部署
service_url = "http://your-ip:8000"

# ngrok 内网穿透
service_url = "https://xxxx.ngrok.io"
```

### 表格 Range

```
A2:B10   # 读取第2-10行的A、B列
C2:D2    # 写入第2行的C、D列
```

### 超时设置

```python
timeout=600  # 10分钟，处理大视频需要
```

---

## 核心公式

```python
# 计算实际行号（最重要！）
row_index = start_row + i

# Range 字符串
range_str = f"C{row_index}:D{row_index}"

# 写入值（必须是二维数组）
values = [[rewritten_text, check_result]]
```

---

## 测试清单

- [ ] 服务运行：`curl http://localhost:8000/health`
- [ ] 飞书表格准备好（A列有视频URL）
- [ ] 获取 `spreadsheet_token` 和 `sheet_id`
- [ ] 小范围测试（2-3行）
- [ ] 检查 C、D 列是否正确填充
- [ ] 扩大范围测试

---

## 故障排查

| 问题         | 检查                                |
| ------------ | ----------------------------------- |
| 服务连接失败 | `curl http://localhost:8000/health` |
| 行号错位     | 确认 `row_index = start_row + i`    |
| 写入失败     | 检查 values 格式：`[[val1, val2]]`  |
| 超时         | 增加 timeout 或减少批量大小         |

---

## 完整示例

```python
# 输入参数
{
  "video_data_json": '[["https://example.com/v1.mp4", "备注1"], ["https://example.com/v2.mp4", "备注2"]]',
  "start_row": 2,
  "service_url": "http://localhost:8000"
}

# 输出结果
{
  "results": '[{"row": 2, "text": "仿写文案1", "check": "pass"}, {"row": 3, "text": "仿写文案2", "check": "pass"}]'
}

# 写回表格
C2: "仿写文案1"   D2: "pass"
C3: "仿写文案2"   D3: "pass"
```
