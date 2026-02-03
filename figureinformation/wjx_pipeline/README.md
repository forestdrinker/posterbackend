# 问卷星音视频自动化处理流水线 (WJX Pipeline)

本项目用于自动化处理问卷星（WJX）收集的音视频及图片数据。主要功能包括：ZIP解压、音频转码（MP4/M4A -> MP3）、Excel数据清洗、以及自动写入 MySQL 数据库。

> **注意**：目前推荐使用 **手动下载 -> 自动处理** 模式，以确保最高的稳定性和数据安全性。

---

## �️ 环境准备

1.  **Python 3.x**: 确保已安装 Python 并添加到 PATH。
    *   当前测试环境: `C:\Program Files\python\python.exe`
2.  **FFmpeg**: 用于音频转码。
    *   请确保 `ffmpeg` 命令在终端可直接运行。
3.  **MySQL 数据库**: 用于存储审核记录。
    *   表结构脚本: `create_table.bat` (仅需运行一次)

### 安装依赖
```bash
pip install -r requirements.txt
```

---

## ⚙️ 配置文件

项目根目录下提供了配置模版 `config.example.env`。请复制一份并在本地重命名为 `config.env`，填入你的实际配置：

```ini
# config.env 示例

# 1. 数据库配置 (必须)
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=your_database
DB_TABLE=wjx_audit_records_v2

# 连接超时优化 (建议保持默认)
DB_CONNECT_TIMEOUT=10
DB_READ_TIMEOUT=30
DB_WRITE_TIMEOUT=30

# 2. 问卷星配置 (可选，仅用于 Selenium 自动下载模式)
# ...
```

---

## 🚀 快速开始 (稳定模式)

### 第一步：准备数据
1.  登录问卷星后台，下载答卷数据。
    *   **Excel**: 下载原本的答卷 Excel 文件。
    *   **附件 ZIP**: 下载包含所有用户上传文件的附件压缩包。
2.  将这两个文件放入项目的 `data/00_downloads/` 目录中。
    *   *注意：文件名不限制，程序会自动识别最新放入的文件。*

### 第二步：运行处理程序
双击运行 `run_pipeline.bat` (或在终端运行)，并加上 `--skip-download` 参数：

```powershell
.\run_pipeline.bat --skip-download
```

**程序将自动执行以下操作：**
1.  **解压**: 将 ZIP 文件解压到 `data/01_extracted/`。
2.  **转码**: 扫描解压后的目录，将所有视频/音频文件转码为 MP3，存入 `data/02_mp3/`。
3.  **入库**: 
    *   读取 Excel 答卷。
    *   自动匹配用户的 MP3 文件（通过 `序号{id}_` 严格正则匹配）。
    *   自动识别半身照/全身照路径。
    *   **将路径转换为相对路径** (如 `data/02_mp3/xxx.mp3`) 并写入 MySQL。

---

## 📂 目录结构说明

```text
wjx_pipeline/
├── data/
│   ├── 00_downloads/   <-- [入口] 放入 Excel 和 ZIP 附件
│   ├── 01_extracted/   <-- [中间] ZIP解压后的原始文件 (含图片/视频)
│   ├── 02_mp3/         <-- [结果] 转码后的 MP3 音频
│   ├── 03_audit/       <-- [归档] 暂未使用的审核目录
│   └── 04_archive/     <-- [归档] 处理完成后的归档目录
├── modules/            <-- Python 源代码模块
├── config.env          <-- 配置文件
├── run_pipeline.bat    <-- 启动脚本
└── requirements.txt    <-- Python依赖
```

---

## 🗄️ 数据库规范

*   **表名**: `wjx_audit_records_v2`
*   **路径规范**: 所有文件路径字段 (`mp3_path`, `half_body_photo_path` 等) 均存储为**相对路径**（相对于项目根目录），并统一使用正斜杠 `/`。
    *   ✅ 正确: `data/02_mp3/10_张三.mp3`
    *   ❌ 错误: `D:\Projects\wjx\data\02_mp3\...`

---

## ❓ 常见问题

**Q: 为什么运行显示 `Lost connection to MySQL server`?**
A: 这是网络连接超时。请检查 `config.env` 中的 `DB_CONNECT_TIMEOUT` 等参数是否已正确配置。

**Q: 重新运行会重复插入数据吗？**
A: 不会。数据库表 `answer_id` 设有唯一索引。重新运行程序时，如果记录已存在，会自动更新（Update），不会重复插入。

**Q: 全身照为什么没显示？**
A: 程序会根据文件名包含 "全身"、"Full" 等关键字自动识别。请确保上传的文件名中包含这些标识。
