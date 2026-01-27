# AI Poster Generator (Poster-2)

这是一个自动化海报生成项目，利用 **Banana API** 生成高质量主题背景，并结合 **Coze Workflow** 进行图文排版，最终批量产出商业级海报。

## 核心功能

1.  **AI 背景生成**：
    - 调用 Banana API (`gemini-3-pro-image-preview` 模型)
    - 自动根据标题和内容生成“红色科技战报”风格的垂直背景图 (9:16)。
2.  **自动排版与合成**：
    - 将生成的背景图 (`backpic`) 传给 Coze Service。
    - 上传本地素材（Logo、主图等）。
    - 自动合成最终海报。
3.  **CSV 批量处理**：
    - 读取 `batch.csv` 文件，自动遍历每一行数据进行生成。
    - 支持断点重试（自动跳过已成功的，或针对失败的进行重试）。
4.  **结果保存**：
    - `outputs/`：存放最终合成的海报。
    - `raw_outputs/`：存放 Coze 返回的中间过程图（如有）。
    - `raw_images/`：存放本地原始素材。

## 环境准备

### 1. 依赖安装
本项目使用 Python 开发。请确保已安装 Python 3.8+，并安装以下依赖：
```bash
pip install requests cozepy
```
*(或者使用 `banana_api_2/requirements.txt` 如果有的话)*

### 2. API Key 配置
Banana API 密钥存储在 `banana_api_2/config.json` 中：
```json
{
  "API_KEY": "你的_BANANA_API_KEY",
  ...
}
```
Coze Token 在 `batch_run.py` 顶部配置。

## 文件结构

- `batch_run.py`: **主程序**。运行此脚本开始批量生成。
- `batch.csv`: **数据源**。包含 `title`, `content`, `logo`, `pic` 列。即将会被处理的数据。
- `batch_real.csv`: **全量数据备份**。包含所有待处理的原始数据。
- `test_banana_single.py`: 用于单独测试 Banana API 是否通畅的脚本。
- `debug_single.py`: 用于调试生成单张图的脚本。
- `run_batch.bat`: Windows 下的一键运行脚本。

## 如何运行

1.  **准备数据**：
    - 确保 `raw_images/` 下有 CSV 中引用的图片文件。
    - 确保 `batch.csv` 内容正确。
    
2.  **开始运行**：
    在终端中执行：
    ```bash
    py batch_run.py
    ```
    或者双击 `run_batch.bat`。

3.  **查看结果**：
    - 运行过程中，程序会实时打印日志。
    - 完成后，请在 `outputs/` 文件夹查看生成的海报。

## 开发与调试

- **单条测试**：如果只想测试一条，可以将 `batch.csv` 中仅保留一行数据（可以用 `batch_real.csv` 还原）。
- **Banana API 测试**：运行 `py test_banana_single.py` 验证背景生成功能。

---
**注意**：如果不小心覆盖了 `batch.csv`，请从 `batch_real.csv` 恢复。
