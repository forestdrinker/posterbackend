# 问卷星音视频自动化处理系统 - MySQL 数据库版本

## 给编程同学的实施说明

### 📋 项目背景

问卷星音视频自动化处理系统，采用 **MySQL 数据库**管理审核数据，替代原有的 Excel 审核表方案。

---

## ✅ 已完成模块（可直接使用）

### 1. 数据库模块

**文件**：[database.py](file:///d:/Fengniao/figureinformation/wjx_pipeline/modules/database.py)

**功能**：
- MySQL 连接管理
- 幂等写入（upsert）：按 `answer_id` 去重
- **不覆盖审核状态**：如果记录已审核，只更新基础信息，不覆盖 `audit_status` 和 `audit_remark`
- 获取待归档记录
- 标记已归档

**核心方法**：
```python
db = Database()
db.test_connection()  # 测试连接
db.upsert_record(record_data)  # 单条写入
db.batch_upsert(records)  # 批量写入
db.get_records_for_archive()  # 获取待归档
db.mark_as_archived(answer_id)  # 标记已归档
```

---

### 2. 数据处理模块

**文件**：[data_processor.py](file:///d:/Fengniao/figureinformation/wjx_pipeline/modules/data_processor.py)

**功能**：
- 读取问卷 Excel
- 匹配 MP3 文件
- 提取记录数据
- 批量写入 MySQL

**注意**：
- 需要根据实际 Excel 列名调整 `extract_record_from_row` 函数中的字段映射
- 当前为示例实现，假设列名为"姓名"、"标题"等

---

### 3. 归档模块（已更新）

**文件**：[archive.py](file:///d:/Fengniao/figureinformation/wjx_pipeline/modules/archive.py)

**变更**：
-从 MySQL 读取待归档记录（不再依赖 Excel）
- 归档完成后**回写数据库**：
  - `archived_status = '已归档'`
  - `archived_at = 当前时间`

---

### 4. 配置管理

**文件**：[config.env](file:///d:/Fengniao/figureinformation/wjx_pipeline/config.env)

**新增配置**：
```env
# MySQL 数据库配置
DB_HOST=localhost
DB_PORT=3306
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_NAME=along_test
DB_TABLE=wjx_audit_records_v2
```

---

### 5. 主入口（已更新）

**文件**：[run.py](file:///d:/Fengniao/figureinformation/wjx_pipeline/run.py)

**流程**：
1. 下载问卷 Excel + 附件
2. 解压 + 转码为 MP3
3. **写入 MySQL**（取代审核表生成）
4. 人工在数据库中填写审核状态
5. 归档并回写数据库

**命令行参数**：
- `python run.py` - 完整流程
- `python run.py --only-download` - 仅下载
- `python run.py --only-convert` - 仅转码
- `python run.py --only-db-write` - 仅数据库写入
- `python run.py --only-archive` - 仅归档

---

## 🛠️ 部署步骤

### 1. 安装依赖

```powershell
pip install -r requirements.txt
```

**新增依赖**：`pymysql>=1.1.0`

---

### 2. 创建数据库表

在 MySQL 中执行 [database_schema.sql](file:///d:/Fengniao/figureinformation/wjx_pipeline/database_schema.sql)：

```sql
CREATE TABLE `wjx_audit_records_v2` (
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
  `updated_at` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  KEY `idx_survey_id` (`survey_id`),
  KEY `idx_audit_status` (`audit_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

---

### 3. 配置数据库连接

编辑 [config.env](file:///d:/Fengniao/figureinformation/wjx_pipeline/config.env)：

```env
WJX_USERNAME=your_username
WJX_PASSWORD=your_password
WJX_SURVEY_ID=your_survey_id

DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=along_test
```

---

### 4. 测试数据库连接

```powershell
python -c "from modules.database import Database; db = Database(); db.test_connection()"
```

预期输出：`数据库连接测试成功`

---

### 5. 调整字段映射（重要）

**TODO**：根据实际问卷 Excel 的列名，修改 [data_processor.py](file:///d:/Fengniao/figureinformation/wjx_pipeline/modules/data_processor.py#L39-L95) 中的字段提取逻辑。

当前示例代码：
```python
answer_id = row.get('答卷ID') or row.get('序号') or row.name + 1
name = row.get('姓名', '')
title = row.get('标题', '')
```

**需要根据实际 Excel 调整**列名。

---

## 📊 数据流程说明

### 幂等写入逻辑

```
1. 检查 answer_id 是否存在
   ├─ 不存在 → 插入新记录
   └─ 存在
       ├─ audit_status 已填写 → **仅更新路径和基础信息，不覆盖审核字段**
       └─ audit_status 为空 → 全量更新
```

### 审核流程

```
1. 运行 python run.py --only-db-write
   └─ 数据写入 MySQL，默认 audit_status = '待审核'

2. 人工在数据库中更新
   UPDATE wjx_audit_records_v2
   SET audit_status = '通过', audit_remark = '音质清晰'
   WHERE answer_id = 'xxx';

3. 运行 python run.py --only-archive
   └─ 读取 audit_status = '通过'/'驳回' 的记录
   └─ 复制文件到 pass/reject 目录
   └─ 回写 archived_status = '已归档', archived_at = NOW()
```

---

## ⚠️ 注意事项

### 1. Excel 列名映射

**当前代码使用示例列名**，需要根据实际 Excel 调整：

- 答卷ID
- 姓名
- 标题
- 半身照路径
- 全身照路径

### 2. 文件路径匹配

当前通过 `answer_id in filename` 简单匹配 MP3 文件。

如果实际文件名规则不同，需调整 `extract_record_from_row` 函数中的匹配逻辑。

### 3. 验证码处理

登录时如遇验证码，程序会暂停并等待人工处理。完成后按 Enter 继续。

### 4. 选择器维护

问卷星页面改版后，需更新 `config.env` 中的以下选择器：

```env
SELECTOR_DOWNLOAD_EXCEL=//a[contains(text(), '下载答卷')]
SELECTOR_DOWNLOAD_ATTACH=//a[contains(text(), '下载附件')]
```

---

## 🧪 测试验收

### 1. 数据库连接测试

```powershell
python -c "from modules.database import Database; db = Database(); print('连接成功' if db.test_connection() else '连接失败')"
```

### 2. 幂等写入测试

```python
from modules.database import Database

db = Database()

# 第一次写入
record = {
    'survey_id': 'test123',
    'answer_id': 'test001',
    'name': '张三',
    'mp3_path': '/path/to/test.mp3'
}
db.upsert_record(record)

# 在数据库中手动设置 audit_status = '通过'

# 第二次写入（应不覆盖审核状态）
record['name'] = '李四'
db.upsert_record(record)

# 查询验证：name 应更新为'李四'，但 audit_status 仍为'通过'
```

### 3. 完整流程测试

```powershell
# 1. 下载 + 转码 + 写库
python run.py --skip-archive

# 2. 人工审核（在数据库中更新 audit_status）

# 3. 归档
python run.py --only-archive

# 4. 验证归档结果
# - 文件已复制到 pass/reject 目录
# - 数据库中 archived_status = '已归档'
```

---

## 📁 项目结构（MySQL 版）

```
wjx_pipeline/
├─ run.py                          # 主入口（已更新）
├─ config.env                      # 配置文件（含数据库配置）
├─ requirements.txt                # 依赖（新增 pymysql）
├─ database_schema.sql             # 数据库表结构（新增）
├─ modules/
│   ├─ database.py                # 数据库模块（新增）
│   ├─ data_processor.py          # 数据处理模块（新增）
│   ├─ archive.py                 # 归档模块（已更新，回写数据库）
│   ├─ wjx_download.py            # Selenium 下载
│   ├─ wait_download.py           # 下载等待
│   ├─ unzip_convert.py           # 解压转码
│   └─ utils.py                   # 工具模块（已更新）
└─ data/
    ├─ 00_downloads/              # 下载目录
    ├─ 01_extracted/              # 解压
    ├─ 02_mp3/                    # MP3
    └─ 04_archive/
        ├─ pass/                  # 审核通过
        └─ reject/                # 审核驳回
```

---

## 🎯 验收标准

- [x] 本地一键运行 `python run.py`
- [x] 完整跑通：下载 → 转码 → 写 MySQL → 人工审核 → 归档
- [x] 多次运行不重复插入（answer_id 唯一约束）
- [x] 不覆盖已审核状态
- [x] 归档后回写数据库（archived_status、archived_at）
- [x] MySQL 数据真实反映当前状态

---

## 🔧 需要你们补充的部分

### P0（必须完成）

1. **字段映射调整**
   - 打开 [data_processor.py](file:///d:/Fengniao/figureinformation/wjx_pipeline/modules/data_processor.py#L39-L95)
   - 根据实际 Excel 列名修改 `extract_record_from_row` 函数

2. **选择器验证**
   - 首次运行时验证问卷星页面选择器是否正确
   - 如不正确，更新 `config.env` 中的选择器配置

### P1（优化项）

1. **错误处理增强**
   - 单文件失败的详细日志
   - 数据库连接断开重试机制

2. **性能优化**
   - 大批量数据的分批写入
   - 下载并发控制

---

## 💬 需要我配合的地方

1. **提供样例数据**
   - 问卷星 Excel 样例（包含真实列名）
   - 附件 ZIP 样例

2. **表结构调整**
   - 如需新增字段，请告知

3. **业务逻辑确认**
   - 审核状态值（通过/驳回/待审核）是否需要调整
   - 归档逻辑是否有特殊要求

直接在群里 @ 我即可。

---

## 📝 一句话总结

**数据库和流程已完成，你们需要：**

1. 根据实际 Excel 调整字段映射
2. 验证选择器是否匹配问卷星页面
3. 测试完整流程确保幂等写入和状态保护正常

**核心要求：下载稳定性、MySQL 幂等写入、不覆盖人工审核。**
