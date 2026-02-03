# API 配置摘要

## ✅ 已配置的 API

### 1. 阿里百炼 ASR（语音识别）

```
端点: https://dashscope.aliyunapi.com/api/v1/services/audio/asr/transcription
模型: paraformer-v2
密钥: sk-31b5a723b24843a088edc671a0e3bc30
```

**文档**: https://help.aliyun.com/zh/dashscope/developer-reference/api-details-14

### 2. DeepSeek（文案仿写）- 金山云

```
端点: https://kspmas.ksyun.com/v1/chat/completions
模型: deepseek-r1-0528
密钥: 44fe3006-e261-4e82-bc5e-2b13faf8712c
提供: 胡超
```

**配置位置**: 
- `config.py` - L16-19
- `.env` - L6-9

### 3. 质检 API - 金山云

```
端点: http://27.159.92.156:5555/check
密钥: （可能不需要）
提供: 宇德
```

**配置位置**: 
- `config.py` - L21-23
- `.env` - L11-13

---

## ⚠️ 待配置的 API

### 静态文件服务器

需要从**宇德**获取：

1. **上传接口** (`STATIC_UPLOAD_URL`)
   - 用于上传 mp3 文件
   - 示例：`http://xxx.com/api/upload`

2. **认证密钥** (`STATIC_UPLOAD_KEY`)
   - 可能是 Bearer Token 或 API Key

3. **访问基础 URL** (`STATIC_BASE_URL`)
   - 用于拼接上传后的文件访问链接
   - 示例：`https://cdn.xxx.com`

**配置位置**: 
- `config.py` - L25-28
- `.env` - L15-18

---

## 配置文件说明

### config.py

主配置类，读取环境变量并提供默认值。

```python
from config import config

# 使用示例
api_key = config.ALIYUN_API_KEY
model = config.DEEPSEEK_MODEL
```

### .env

环境变量文件，实际密钥存储位置。

```env
# 格式
KEY_NAME=value

# 注意：不要提交到 Git
```

### .env.example

环境变量模板，用于参考。

---

## 使用说明

### 修改配置

1. 编辑 `.env` 文件
2. 重启服务：`python main.py`

### 验证配置

```python
python test_setup.py
```

---

## 安全提醒

> [!WARNING]
> 安全最佳实践

1. **不要提交 `.env` 到 Git**
   - 已在 `.gitignore` 中配置
   
2. **定期轮换密钥**
   - 特别是生产环境

3. **限制 IP 访问**
   - 如果可能，配置 API 白名单

---

## 联系人

| 系统           | 联系人 | 负责内容        |
| -------------- | ------ | --------------- |
| DeepSeek API   | 胡超   | 金山云 LLM 配置 |
| 质检 API       | 宇德   | 金山云质检服务  |
| 静态文件服务器 | 宇德   | 文件上传和 CDN  |
| 阿里百炼       | -      | 已提供          |
