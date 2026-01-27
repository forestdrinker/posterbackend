# 问卷星音视频自动化处理系统（MySQL 版）

## 项目简介

本项目用于自动化处理问卷星项目中的音视频附件，在**不使用问卷星官方 API** 的前提下，实现：

1. 自动登录问卷星并下载答卷 Excel 和音视频附件
2. 解压附件并统一转为 MP3 格式
3. 将数据写入 **MySQL 数据库**（`wjx_audit_records_v2` 表）
4. 人工在数据库中填写审核状态
5. 根据审核状态自动归档文件并回写数据库

**核心特性**：
- ✅ **幂等写入**：按 `answer_id` 去重，重复运行不重复插入
- ✅ **审核状态保护**：已审核的记录不会被覆盖
- ✅ **自动归档回写**：归档后自动更新 `archived_status` 和 `archived_at`

## 🚀 快速开始 (Windows)

本项目已内置快捷运行脚本，**无需手动输入复杂命令**。确保已配置好 `config.env` 后双击运行以下脚本即可：

| 脚本文件               | 功能描述             | 备注                               |
| :--------------------- | :------------------- | :--------------------------------- |
| **`run_pipeline.bat`** | **一键运行完整流程** | 包含：下载 -> 转码 -> 入库 -> 归档 |
| `test_db.bat`          | 测试数据库连接       | 建议首次运行前执行                 |
| `create_table.bat`     | 初始化数据库表结构   | 仅需执行一次                       |

> **提示**: 这些脚本会自动使用系统中的 `C:\Program Files\python\python.exe`，无需手动配置 Python 环境变量。

## 环境要求

### 必需软件

- **Python**: 3.8 或更高版本
- **Chrome 浏览器**: 最新版本
- **FFmpeg**: 用于音视频转码
- **MySQL**: 5.7 或更高版本

### 安装 FFmpeg

#### Windows
1. 下载 FFmpeg: https://ffmpeg.org/download.html
2. 解压到任意目录（如 `C:\ffmpeg`）
3. 将 `bin` 目录添加到系统环境变量 PATH
4. 验证安装：打开 PowerShell，运行 `ffmpeg -version`

#### macOS
```bash
brew install ffmpeg
```

#### Linux
```bash
sudo apt-get install ffmpeg
```

## 安装步骤

### 1. 克隆或下载项目

将项目下载到本地。

### 2. 安装 Python 依赖

推荐使用以下命令确保安装到正确的 Python 环境：

```bash
cd wjx_pipeline
& "C:\Program Files\python\python.exe" -m pip install -r requirements.txt
```

**依赖清单**：
- selenium - 浏览器自动化
- webdriver-manager - ChromeDriver 管理
- pandas - Excel 处理
- openpyxl - Excel 读写
- python-dotenv - 配置管理
- **pymysql** - MySQL 连接

### 3. 创建 MySQL 数据库表

在 MySQL 中创建数据库（如已有 `along_test` 库可跳过）：

```sql
CREATE DATABASE IF NOT EXISTS along_test DEFAULT CHARSET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

执行表结构 SQL（`database_schema.sql`）：

```bash
mysql -u your_user -p along_test < database_schema.sql
```

或手动执行：

```sql
USE along_test;

CREATE TABLE IF NOT EXISTS `wjx_audit_records_v2` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `survey_id` VARCHAR(100) NOT NULL,
  `answer_id` VARCHAR(100) NOT NULL UNIQUE,
  `half_body_photo_path` VARCHAR(500),
  `full_body_photo_path` VARCHAR(500),
  `original_media_path` VARCHAR(500),
  `mp3_path` VARCHAR(500),
  `name` VARCHAR(100),
  `title` VARCHAR(8),
  `audit_status` VARCHAR(20) DEFAULT '待审核',
  `audit_remark` TEXT,
  `archived_status` VARCHAR(20) DEFAULT '未归档',
  `archived_at` DATETIME,
  `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

### 4. 配置 config.env

复制 `config.env` 文件，填写必要信息：

```env
# 问卷星账号（必填）
WJX_USERNAME=your_username
WJX_PASSWORD=your_password
WJX_SURVEY_ID=your_survey_id

# MySQL 数据库（必填）
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=along_test
```

**如何获取问卷 ID:**

问卷后台 URL 格式通常为: `https://www.wjx.cn/vj/12345678.aspx`

其中 `12345678` 就是问卷 ID。

### 5. 测试数据库连接

建议直接运行 **`test_db.bat`**。

或者使用命令行：

```bash
& "C:\Program Files\python\python.exe" test_database.py
```

预期输出：`✅ 数据库连接成功`

## 使用方法

### 完整流程（推荐）

双击 **`run_pipeline.bat`** 即可一键运行。

或者手动执行：

```bash
& "C:\Program Files\python\python.exe" run.py
```

执行顺序：
1. ✅ 下载答卷 Excel 和附件
2. ✅ 解压并转码为 MP3
3. ✅ 写入 MySQL 数据库
4. ⏸️ **人工审核**（在数据库中填写审核状态）
5. ✅ 运行归档：`python run.py --only-archive`

### 人工审核步骤

#### 方式 1：SQL 命令行

```sql
-- 查看待审核记录
SELECT answer_id, name, mp3_path, audit_status
FROM wjx_audit_records_v2
WHERE audit_status = '待审核';

-- 批量通过
UPDATE wjx_audit_records_v2
SET audit_status = '通过', audit_remark = '音质清晰'
WHERE answer_id IN ('001', '002', '003');

-- 批量驳回
UPDATE wjx_audit_records_v2
SET audit_status = '驳回', audit_remark = '音质不清'
WHERE answer_id IN ('004', '005');
```

#### 方式 2：Navicat / MySQL Workbench

直接在图形界面中编辑 `audit_status` 和 `audit_remark` 字段。

### 分步执行

```bash
# 仅下载
python run.py --only-download

# 仅转码
python run.py --only-convert

# 仅写入数据库
python run.py --only-db-write

# 仅归档
python run.py --only-archive
```

### 跳过某些步骤

```bash
# 跳过下载（使用已下载的文件）
python run.py --skip-download

# 跳过转码（使用已转好的 MP3）
python run.py --skip-convert

# 跳过数据库写入
python run.py --skip-db-write
```

## 目录结构

```
wjx_pipeline/
├─ run.py                    # 主入口
├─ config.env                # 配置文件
├─ requirements.txt          # Python 依赖
├─ database_schema.sql       # MySQL 表结构
├─ README.md                 # 使用说明
├─ DEVELOPER_GUIDE.md        # 开发者指南
├─ modules/                  # 核心模块
│   ├─ wjx_download.py      # Selenium 下载
│   ├─ wait_download.py     # 下载等待
│   ├─ unzip_convert.py     # 解压转码
│   ├─ data_processor.py    # 数据处理（新）
│   ├─ database.py          # MySQL 操作（新）
│   ├─ archive.py           # 归档
│   └─ utils.py             # 工具函数
└─ data/                     # 数据目录
    ├─ 00_downloads/        # 浏览器下载目录
    ├─ 01_extracted/        # 解压后的原始文件
    ├─ 02_mp3/              # 转码后的 MP3
    └─ 04_archive/          # 归档目录
        ├─ pass/            # 通过的文件
        └─ reject/          # 驳回的文件
```

## 数据库审核流程

### 1. 数据写入

运行完整流程后，数据会写入 MySQL：

```sql
SELECT * FROM wjx_audit_records_v2 WHERE audit_status = '待审核';
```

### 2. 填写审核状态

在 `audit_status` 列填写：

- **通过**: 归档到 `data/04_archive/pass/`
- **驳回**: 归档到 `data/04_archive/reject/`
- **待审核**: 不处理

可选填写 `audit_remark` 备注。

### 3. 执行归档

```bash
python run.py --only-archive
```

归档完成后，数据库会自动更新：
- `archived_status` = '已归档'
- `archived_at` = 当前时间

### 4. 幂等性保证

再次运行流程时：

- **已审核记录**：仅更新文件路径，**不覆盖** `audit_status` 和 `audit_remark`
- **新答卷**：插入新记录，默认 `audit_status = '待审核'`

## 常见问题

### 1. 数据库连接失败

检查 `config.env` 中的数据库配置：

```env
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=along_test
```

测试连接：

```bash
mysql -u root -p -e "USE along_test; SHOW TABLES;"
```

### 2. 遇到验证码怎么办？

程序会检测登录状态，如遇验证码会暂停，提示你手动处理。在浏览器中完成验证码后，按 Enter 继续。

### 3. 页面改版导致选择器失效

打开 `config.env`，修改对应的选择器配置：

```env
SELECTOR_DOWNLOAD_EXCEL=//a[contains(text(), '下载答卷')]
SELECTOR_DOWNLOAD_ATTACH=//a[contains(text(), '下载附件')]
```

使用浏览器开发者工具（F12）查看实际的元素选择器。

### 4. 下载超时

增加超时时间（单位：秒）：

```env
DOWNLOAD_TIMEOUT=600
```

### 5. FFmpeg 转码失败

检查 FFmpeg 是否正确安装：

```bash
ffmpeg -version
```

单个文件失败不会中断流程，会记录在日志中。

### 6. 重复运行会覆盖审核结果吗？

**不会**。数据库采用幂等写入策略：

- `answer_id` 已存在且有审核状态 → **仅更新路径，不覆盖审核字段**
- `answer_id` 已存在但未审核 → 全量更新
- `answer_id` 不存在 → 插入新记录

### 7. 如何查看日志？

日志同时输出到：

- 控制台（实时查看）
- `wjx_pipeline.log` 文件（完整记录）

查看最近 50 行日志：

```bash
# Windows PowerShell
Get-Content wjx_pipeline.log -Tail 50

# Linux/Mac
tail -50 wjx_pipeline.log
```

## 维护指南

### 更新选择器

问卷星页面改版后，可能需要更新选择器。步骤：

1. 打开浏览器，登录问卷星
2. 进入问卷后台
3. 按 F12 打开开发者工具
4. 使用"选择元素"工具（Ctrl+Shift+C）点击下载按钮
5. 复制元素的 XPath 或 CSS Selector
6. 更新 `config.env` 中的对应配置

### 自定义审核表字段

修改 `modules/audit_table.py` 中的 `create_audit_table` 函数，调整字段定义。

## 技术架构

- **Selenium**: 模拟浏览器操作
- **webdriver-manager**: 自动管理 ChromeDriver
- **Pandas**: Excel 读写和数据处理
- **FFmpeg**: 音视频转码
- **python-dotenv**: 配置管理

## 许可

内部项目使用。

## 联系方式

有问题请联系项目维护者。

---

**注意事项**:

- 本方案不使用官方 API，依赖页面结构，可能需要定期维护
- 适用于中小体量（≤500 份/批）
- 建议在稳定网络环境下运行
- 首次运行建议使用测试问卷验证
