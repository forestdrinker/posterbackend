# Coze 批量海报生成器 (Poster-1)

这是一个自动化的海报批量生成工具，专为 Coze 工作流设计。它可以读取 CSV 数据，自动上传图片素材，调用 Coze API 生成海报并下载到本地。

## 🚀 快速开始

### 1. 准备素材
将您所有需要制作的主图（.jpg, .png 等）放入 **`raw_images`** 文件夹中。
*(如果没有这个文件夹，请手动创建，或运行一次 `scan_to_csv.py` 自动创建)*

### 2. 生成任务列表
双击运行 **`scan_to_csv.py`**（或在终端运行）。
- 它会自动扫描 `raw_images` 里的所有图片。
- 生成一个 **`batch.csv`** 文件。
- 自动填充默认标题（文件名）和默认文案。

### 3. (可选) 修改文案
使用 Excel 或记事本打开 `batch.csv`，修改您想要的标题或内容。
*注意：请勿修改列名 (title, content, logo, pic)。*

### 4. 开始生产
双击运行 **`run_batch.bat`** (推荐) 或 `batch_run.py`。
- 脚本会自动上传 logo 和主图。
- 调用 Coze 工作流生成海报。
- 结果保存在 **`outputs`** 文件夹中。

---

## 📂 文件说明

- **`batch_run.py`**: 核心生产脚本。使用 PAT 鉴权，支持自动重试和 CSV 编码识别。
- **`scan_to_csv.py`**: 辅助工具。快速将文件夹里的图片转换为 CSV 任务列表。
- **`run_batch.bat`**: Windows 启动脚本。自动使用正确的 Python 环境运行。
- **`batch.csv`**: 任务数据文件。脚本读取此文件来决定生成什么。
- **`logo.png`**: 通用 Logo 图片。所有海报默认使用此 Logo。
- **`outputs/`**: 存放生成的最终海报。
- **`raw_images/`**: 存放原始图片素材。

## ⚙️ 配置说明

### Token (PAT)
脚本使用长期有效的个人访问令牌 (PAT)。如果需要更换 Token，请在 `batch_run.py`文件中找到 `API_TOKEN` 变量进行修改。
- 权限要求：`Workflows` 和 `Files` (或 Datasets)。

### API 限制
为避免触发频率限制，脚本在每张海报生成后会自动暂停 1 秒。

## ❓ 常见问题

**Q: 报错 `ModuleNotFoundError: No module named 'requests'`**
A: 请使用 `run_batch.bat` 运行，或确保您的 Python 环境安装了依赖 (`pip install requests`)。

**Q: 生成的海报没有 Logo？**
A: 请确保 `batch.csv` 中的 `logo` 列路径正确，且文件存在。默认使用当前目录下的 `logo.png`。

**Q: 中文乱码？**
A: 脚本已内置编码自动识别（支持 GBK 和 UTF-8），通常不会出现乱码。建议使用 Excel 编辑 CSV。
