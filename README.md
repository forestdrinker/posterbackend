# 🎨 Poster 海报批量生成系统

AI 驱动的海报自动化生成解决方案，支持批量生产与精品定制两种模式。

---

## 📂 项目结构

```
Poster/
├── Poster-1/        # 方案一：纯 Coze 快速批量方案
├── Poster-2/        # 方案二：Banana API + Coze 精品定制方案
└── README.md        # 本文档
```

---

## ⚡ 方案对比

| 对比维度     | 方案一 (Poster-1)   | 方案二 (Poster-2)                |
| ------------ | ------------------- | -------------------------------- |
| **技术栈**   | 纯 Coze Workflow    | Banana API (Gemini 3 Pro) + Coze |
| **生成速度** | 5-8 秒/张           | 65-128 秒/张                     |
| **批量效率** | 229 张 ≈ 20-30 分钟 | 229 张 ≈ 4-8 小时                |
| **成本**     | ¥0.75/张            | ¥1/张                            |
| **背景质量** | Coze 模板           | AI 定制红色科技战报风格          |
| **适用场景** | 大批量标准化生产    | 小批量高质量精品                 |
| **推荐规模** | 100+ 张             | <20 张                           |

### 核心差异

**方案一优势：**
- ✅ 速度快 13-16 倍
- ✅ 成本更低（¥0.75 vs ¥1）
- ✅ 稳定性高，单一 API 依赖

**方案二优势：**
- 🎨 AI 生成定制背景
- 🔧 Prompt 完全可控
- 💎 视觉效果震撼

---

## 🚀 快速开始

### 方案一：快速批量生产（推荐大批量）

#### 1. 环境要求
```bash
Python 3.8+
pip install requests cozepy
```

#### 2. 准备素材
```bash
cd Poster-1
# 将图片放入 raw_images/ 文件夹
```

#### 3. 生成任务列表
```bash
python scan_to_csv.py
# 生成 batch.csv，可用 Excel 编辑标题和文案
```

#### 4. 开始批量生产
```bash
# Windows
run_batch.bat

# 或直接运行
python batch_run.py
```

#### 5. 查看结果
- **成品海报：** `outputs/output1.png, output2.png, ...`
- **中间过程：** `raw_outputs/output1_raw.png, ...`

---

### 方案二：AI 精品定制（推荐精品小批量）

#### 1. 环境要求
```bash
Python 3.8+
pip install requests cozepy
```

#### 2. 配置 Banana API
编辑 `Poster-2/banana_api_2/config.json`：
```json
{
  "API_KEY": "你的_Banana_API_密钥"
}
```

#### 3. 准备数据
```bash
cd Poster-2
# 编辑 batch.csv，填入标题、内容、Logo 和主图路径
```

#### 4. 测试单张生成
```bash
python test_banana_single.py  # 验证 Banana API 连通性
```

#### 5. 批量生成
```bash
python batch_run.py
```

#### 工作流程
1. **AI 背景生成（60-120 秒）：** Banana API 根据标题和内容生成红色科技战报风格背景
2. **排版合成（3-5 秒）：** Coze 将 Logo 和主图叠加到 AI 背景上
3. **下载保存：** 保存到 `outputs/` 文件夹

---

## 📋 CSV 数据格式

两个方案使用相同的 CSV 格式：

```csv
title,content,logo,pic
"三头六臂AI赋能卡
AI让客主动来找你","让想要健康的人，主动来找你",.\logo.png,raw_images\image1.jpeg
```

**字段说明：**
- `title`：主标题（支持多行，用 `\n` 换行）
- `content`：副标题/内容文案
- `logo`：Logo 图片路径
- `pic`：主图路径

---

## ⚙️ 配置说明

### Coze Token
在各自的 `batch_run.py` 中修改：
```python
coze_api_token = 'your_pat_token_here'
```

### Workflow ID
- **方案一：** `7598481468436480052`
- **方案二：** `7597770967998251059`

### Banana API（仅方案二）
模型：`gemini-3-pro-image-preview`  
尺寸：`9:16` (竖版)  
分辨率：`4K`

---

## 💡 使用建议

### 场景一：大批量生产（200+ 张）
**推荐：方案一**
- 耗时：~30 分钟
- 成本：~¥150
- 适合：日常批量、标准化海报

### 场景二：精品展示（<10 张）
**推荐：方案二**
- 耗时：~10 分钟
- 成本：~¥10
- 适合：核心推广、首发海报

### 场景三：混合策略
**推荐：方案二（5-10 张精品） + 方案一（200+ 张常规）**
- 总耗时：<1 小时
- 总成本：~¥160
- 兼顾质量与效率

---

## 🔧 常见问题

### Q: 生成速度慢怎么办？
A: 方案一速度已经很快（5-8 秒/张）。方案二需要 AI 生成背景，耗时 1-2 分钟是正常的。

### Q: 如何降低成本？
A: 大批量任务使用方案一，单张成本仅 ¥0.005。方案二适合小批量精品。

### Q: 中文乱码怎么办？
A: 脚本已内置 UTF-8 和 GBK 自动识别。建议用 Excel 编辑 CSV。

### Q: Banana API 超时？
A: 单次任务最多等待 5 分钟（60 次 × 5 秒轮询），超时自动跳过。

### Q: Logo 没有显示？
A: 检查 `batch.csv` 中的 `logo` 路径是否正确，文件是否存在。

---

## 📊 性能数据

### 方案一实测数据（229 张任务）
- 总耗时：23 分钟
- 成功率：100%
- 平均速度：6 秒/张
- 总成本：¥171.75

### 方案二实测数据（5 张测试）
- 总耗时：8 分钟
- 成功率：100%
- 平均速度：96 秒/张
- 总成本：¥5.00

---

## 📄 License

MIT License

---

## 🙋 技术支持

如有问题，请查看各方案目录下的 `README.md` 详细文档。

**仓库地址：** https://codeup.aliyun.com/6966219d7a1ed8d3da00e136/Poster.git
