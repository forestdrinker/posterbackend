# ✅ 服务部署成功！

## 服务状态

🟢 **运行中** - `http://localhost:8000`

```
[2026-01-29 11:00:27] INFO - 启动服务: 0.0.0.0:8000
[2026-01-29 11:00:27] INFO - 阿里百炼 API Key: sk-31b5a7...
⚠️  未配置 STATIC_UPLOAD_URL，请联系宇德
 * Running on http://0.0.0.0:8000
```

### 健康检查

```powershell
curl http://localhost:8000/health
# 响应: {"status": "ok"} (200)
```

---

## 已完成

- ✅ ffmpeg 已安装（8.0.1）
- ✅ Python 依赖已安装
- ✅ 服务启动成功
- ✅ 阿里百炼 ASR 配置
- ✅ DeepSeek API 配置
- ✅ 质检 API 配置

## 待完成

- ⚠️ 静态文件服务器配置（联系宇德）

---

## 测试完整流程

**注意**: 因为还没配置静态文件服务器，完整流程会在上传 mp3 步骤失败。可以先测试前面的步骤。

### 准备测试视频

找一个公网可访问的测试视频 URL，例如：
- 你们自己的视频链接
- 或者临时上传一个到飞书

### 测试 API

```powershell
# PowerShell 测试
$body = @{
    video_url = "https://example.com/test.mp4"
    row_index = 1
} | ConvertTo-Json

Invoke-WebRequest -Uri http://localhost:8000/process_video `
  -Method POST `
  -ContentType "application/json" `
  -Body $body
```

### 预期流程

1. ✅ 下载视频
2. ✅ 转换为 mp3  
3. ❌ 上传 mp3（会失败，因为缺配置）
4. ⏸️ ASR 识别（等步骤3完成）
5. ⏸️ 文案仿写
6. ⏸️ 质检

---

## 配置静态文件服务器后

找宇德获取以下信息，填入 `.env`：

```env
# 静态文件服务器配置
STATIC_UPLOAD_URL=http://xxx/api/upload
STATIC_UPLOAD_KEY=xxx
STATIC_BASE_URL=https://cdn.xxx.com
```

然后重启服务：
1. 按 `Ctrl+C` 停止当前服务
2. 重新运行 `py main.py`

---

## 集成到 Coze

服务地址（内网）：
```
http://localhost:8000
```

如果需要 Coze 访问，需要：
1. 部署到有公网 IP 的服务器
2. 或使用内网穿透工具（如 ngrok）

### 临时测试（内网穿透）

```powershell
# 使用 ngrok（如果安装了）
ngrok http 8000
```

会得到一个公网地址，例如：
```
https://xxxx.ngrok.io
```

在 Coze 中使用这个地址替换 `http://localhost:8000`

---

## 下一步

1. **获取静态服务器配置**
   - 联系宇德
   - 更新 `.env`
   - 重启服务

2. **完整测试**
   - 使用真实视频测试
   - 验证 ASR 准确度
   - 验证文案质量

3. **部署到服务器**
   - 选择服务器
   - 配置公网访问
   - 使用 Docker 部署（可选）

4. **集成 Coze**
   - 配置服务器地址
   - 按 `coze_example.py` 编写代码节点
   - 测试飞书表格读写

---

## 服务管理

### 停止服务
按 `Ctrl+C`

### 查看日志
日志会直接显示在终端

### 修改配置
1. 编辑 `.env`
2. 重启服务

### 查看临时文件
```
d:\Fengniao\feishudownload\video-text-service\temp\
```

临时文件会自动清理，但建议定期检查。
