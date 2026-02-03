# 视频转文案处理服务

为 Coze 工作流提供视频处理后端服务。

## 功能

1. **下载视频** - 从 URL 下载视频文件
2. **转换 mp3** - 使用 ffmpeg 提取音频
3. **上传文件** - 上传到静态服务器生成公网链接
4. **ASR 识别** - 调用阿里百炼 Paraformer-v2 转文字
5. **文案仿写** - 调用 DeepSeek API 优化文案
6. **质检** - 调用质检 API 检查合规性

## 安装

### 前置要求

- Python 3.9+
- ffmpeg 命令行工具

#### Windows 安装 ffmpeg

```powershell
# 使用 Chocolatey
choco install ffmpeg

# 或手动下载
# https://ffmpeg.org/download.html
```

#### Linux 安装 ffmpeg

```bash
sudo apt-get update
sudo apt-get install ffmpeg
```

### 安装 Python 依赖

```bash
cd d:\Fengniao\feishudownload\video-text-service
pip install -r requirements.txt
```

## 配置

### 环境变量

复制 `.env.example` 到 `.env`，填写以下信息：

```env
# ✅ 已配置
ALIYUN_API_KEY=sk-31b5a723b24843a088edc671a0e3bc30

# ⚠️ 待补充（问胡超）
DEEPSEEK_API_URL=
DEEPSEEK_API_KEY=

# ⚠️ 待补充（问宇德）
QUALITY_CHECK_API_URL=
QUALITY_CHECK_API_KEY=
STATIC_UPLOAD_URL=
STATIC_UPLOAD_KEY=
STATIC_BASE_URL=
```

## 运行

### 开发模式

```bash
python main.py
```

服务将在 `http://0.0.0.0:8000` 启动。

### Docker 部署

```bash
# 构建镜像
docker build -t video-text-service .

# 运行容器
docker run -d \
  --name video-text-service \
  -p 8000:8000 \
  --env-file .env \
  video-text-service
```

## API 文档

### POST `/process_video`

处理视频并返回结果。

**请求示例**：

```json
{
  "video_url": "https://example.com/video.mp4",
  "row_index": 5
}
```

**响应示例（成功）**：

```json
{
  "status": "success",
  "row_index": 5,
  "data": {
    "original_text": "识别的原文...",
    "rewritten_text": "仿写后的文案...",
    "check_result": "pass",
    "mp3_url": "https://static.example.com/audio/xxx.mp3"
  }
}
```

**响应示例（失败）**：

```json
{
  "status": "error",
  "row_index": 5,
  "error_message": "下载视频失败: 超时"
}
```

### GET `/health`

健康检查。

**响应**：

```json
{
  "status": "ok"
}
```

## Coze 工作流集成

在 Coze 代码节点中调用：

```python
import requests

def process_videos(video_urls, start_row):
    results = []
    
    for i, video_url in enumerate(video_urls):
        row_index = start_row + i
        
        response = requests.post(
            "http://your-server:8000/process_video",
            json={
                "video_url": video_url,
                "row_index": row_index
            },
            timeout=600
        )
        
        result = response.json()
        results.append(result)
    
    return results
```

## 目录结构

```
video-text-service/
├── main.py              # Flask 主服务
├── config.py            # 配置管理
├── requirements.txt     # Python 依赖
├── Dockerfile           # Docker 配置
├── .env                 # 环境变量（不提交到 Git）
├── .env.example         # 环境变量示例
├── modules/
│   ├── video_processor.py   # 视频下载和转码
│   ├── asr_client.py         # 阿里百炼 ASR
│   ├── deepseek_client.py    # DeepSeek 仿写
│   └── quality_check.py      # 质检 API
├── utils/
│   ├── file_upload.py        # 文件上传
│   └── logger.py             # 日志工具
└── temp/                     # 临时文件目录
```

## 待办事项

- [ ] 从胡超获取 DeepSeek API 信息
- [ ] 从宇德获取质检 API 信息
- [ ] 从宇德获取静态文件服务器上传接口
- [ ] 测试完整流程
- [ ] 部署到服务器

## 注意事项

1. **ffmpeg 必须安装**：确保 `ffmpeg` 命令在 PATH 中可用
2. **临时文件清理**：处理完成后会自动清理视频和 mp3 文件
3. **超时设置**：大视频文件可能需要较长处理时间
4. **并发限制**：建议不要同时处理过多视频
