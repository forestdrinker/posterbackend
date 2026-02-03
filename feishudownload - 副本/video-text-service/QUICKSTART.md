# 🚀 快速启动指南

## ✅ 已完成配置

- [x] 阿里百炼 ASR API
- [x] DeepSeek API（金山云）
- [x] 质检 API（金山云）

## ⚠️ 待完成配置

- [ ] 静态文件服务器（问宇德）
  - `STATIC_UPLOAD_URL` - 上传接口
  - `STATIC_UPLOAD_KEY` - 认证密钥
  - `STATIC_BASE_URL` - 访问基础 URL

## 部署步骤

### 1. 安装 ffmpeg

```powershell
# Windows (使用 Chocolatey)
choco install ffmpeg

# 或手动下载安装
# https://ffmpeg.org/download.html
```

验证安装：
```powershell
ffmpeg -version
```

### 2. 安装 Python 依赖

```powershell
cd d:\Fengniao\feishudownload\video-text-service
pip install -r requirements.txt
```

### 3. 配置静态文件服务器

编辑 `.env` 文件，向宇德确认并填写：

```env
STATIC_UPLOAD_URL=http://xxx/upload
STATIC_UPLOAD_KEY=xxx
STATIC_BASE_URL=http://xxx
```

### 4. 启动服务

```powershell
python main.py
```

看到以下输出说明成功：
```
[2026-01-29 10:42:00] INFO - 启动服务: 0.0.0.0:8000
[2026-01-29 10:42:00] INFO - 阿里百炼 API Key: sk-31b5a7...
 * Running on http://0.0.0.0:8000
```

### 5. 测试服务

```powershell
# 健康检查
curl http://localhost:8000/health

# 测试处理（需要真实视频 URL）
curl -X POST http://localhost:8000/process_video ^
  -H "Content-Type: application/json" ^
  -d "{\"video_url\": \"https://example.com/test.mp4\", \"row_index\": 1}"
```

## Coze 工作流接入

在 Coze 代码节点中：

```python
import requests
import json

# 你的服务器地址（部署后填写）
SERVICE_URL = "http://your-server-ip:8000/process_video"

# 从飞书表格读取的数据
video_data_list = json.loads(video_urls_json)
start_row = 2

# 处理并写回
for i, video_data in enumerate(video_data_list):
    row_index = start_row + i
    
    # 调用处理服务
    response = requests.post(
        SERVICE_URL,
        json={
            "video_url": video_data["url"],
            "row_index": row_index
        },
        timeout=600
    )
    
    result = response.json()
    
    # 写回飞书表格
    if result["status"] == "success":
        range_str = f"C{row_index}:D{row_index}"
        values = [[
            result["data"]["rewritten_text"],
            result["data"]["check_result"]
        ]]
        # 调用"写入范围"插件写入
```

## 配置说明

### API 密钥（已配置）

| API          | 地址                    | 密钥          | 模型             |
| ------------ | ----------------------- | ------------- | ---------------- |
| 阿里百炼 ASR | dashscope.aliyunapi.com | sk-31b5a72... | paraformer-v2    |
| DeepSeek     | kspmas.ksyun.com/v1     | 44fe3006...   | deepseek-r1-0528 |
| 质检         | 27.159.92.156:5555      | -             | -                |

### 文件路径

- 服务目录：`d:\Fengniao\feishudownload\video-text-service\`
- 临时文件：`temp/` （自动创建）
- 配置文件：`.env`

## 常见问题

### Q: 提示 ffmpeg 未找到？
A: 安装 ffmpeg 并确保在 PATH 中：`choco install ffmpeg`

### Q: 质检 API 返回格式不对？
A: 联系宇德确认 API 返回格式，可能需要调整 `modules/quality_check.py`

### Q: 静态文件上传失败？
A: 检查 `.env` 中的 `STATIC_UPLOAD_URL` 配置是否正确

### Q: 处理超时？
A: Coze 调用时增加 timeout（建议 600 秒），或优化视频大小

## 下一步

1. ✅ API 配置已完成（除静态服务器）
2. ⏳ 部署服务器并启动
3. ⏳ 在 Coze 工作流中集成
4. ⏳ 用真实数据测试完整流程
