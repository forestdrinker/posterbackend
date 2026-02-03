# Coze 工作流替代方案 - 使用 HTTP Request 节点

## ⚠️ Code 节点的问题

Coze 的 Python Code 节点对 async/await 和 HTTP 请求支持有限，经常出现：
- `a coroutine was expected` 错误
- 导入语法问题
- HTTP 请求限制

## ✅ 推荐方案：使用 HTTP Request 节点

不使用 Code 节点调用服务，改用 **HTTP Request** 节点 + **Loop** 循环。

---

## 新的工作流结构

```
1. Start（开始）
   ↓
2. read_rows（读取飞书表格）
   ↓
3. Loop（循环处理每一行）
   ├─ HTTP Request（调用处理服务）
   ├─ 条件判断（检查成功/失败）
   └─ 写入范围（立即写回当前行）
   ↓
4. End（结束）
```

---

## 详细步骤

### 步骤 1：Start 节点

```yaml
输入变量:
  spreadsheet_token: "FchmsBwBjhQRkxtYaXOcPD7VnXf"
  sheet_id: ""
  start_row: 2
  num_rows: 10
  service_url: "http://localhost:8000"
```

### 步骤 2：read_rows 节点

```yaml
节点: read_rows
配置:
  spreadsheet_token: {{Start.spreadsheet_token}}
  sheet_id: {{Start.sheet_id}}
  start_row: {{Start.start_row}}
  num_rows: {{Start.num_rows}}
```

### 步骤 3：Loop 节点

```yaml
节点: Loop（循环）
循环数据: {{read_rows.data.values}}
循环索引变量: index
循环项变量: row_data
```

**在循环内部添加以下子节点：**

#### 3.1 计算当前行号（Set Variable 节点）

```yaml
节点: Set Variable（设置变量）
变量名: current_row
值: {{Start.start_row}} + {{index}}
```

#### 3.2 HTTP Request 节点

```yaml
节点: HTTP Request
方法: POST
URL: {{Start.service_url}}/process_video
Headers:
  Content-Type: application/json
Body (JSON):
  {
    "video_url": "{{row_data[0]}}",
    "row_index": {{current_row}}
  }
Timeout: 600000  (10分钟，单位毫秒)
```

**输出变量**：
- `response.status`: HTTP 状态码
- `response.data`: 返回的 JSON 数据

#### 3.3 条件判断（If-Else 节点）

```yaml
节点: If-Else
条件: {{response.status}} == 200 AND {{response.data.status}} == "success"
```

**True 分支**：写入成功结果

```yaml
节点: Feishu Spreadsheet - Write Range
spreadsheet_token: {{Start.spreadsheet_token}}
sheet_id: {{Start.sheet_id}}
range: "C{{current_row}}:D{{current_row}}"
values: [[
  "{{response.data.data.rewritten_text}}",
  "{{response.data.data.check_result}}"
]]
```

**False 分支**：写入错误信息

```yaml
节点: Feishu Spreadsheet - Write Range
spreadsheet_token: {{Start.spreadsheet_token}}
sheet_id: {{Start.sheet_id}}
range: "C{{current_row}}:D{{current_row}}"
values: [[
  "错误: {{response.data.error_message}}",
  "error"
]]
```

### 步骤 4：End 节点

循环结束后，工作流完成。

---

## 流程图

```
┌─────────────┐
│   Start     │
│  定义变量    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ read_rows   │
│  读取表格    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│    Loop     │ ◄─────┐
│  遍历每一行  │       │
└──────┬──────┘       │
       │              │
       ▼              │
┌─────────────┐       │
│计算当前行号  │       │
│current_row  │       │
└──────┬──────┘       │
       │              │
       ▼              │
┌─────────────┐       │
│HTTP Request │       │
│调用处理服务  │       │
└──────┬──────┘       │
       │              │
       ▼              │
┌─────────────┐       │
│  If-Else    │       │
│ 判断成功?    │       │
└──┬────────┬─┘       │
   │ True   │ False   │
   ▼        ▼         │
 写入结果  写入错误    │
   │        │         │
   └────────┴─────────┘
       │
       ▼
┌─────────────┐
│    End      │
└─────────────┘
```

---

## 优势

✅ **不需要 Code 节点** - 避免 async/coroutine 问题  
✅ **实时写回** - 每处理完一行立即写回，不用等全部完成  
✅ **可视化调试** - 在 Coze 界面可以看到每步执行  
✅ **错误隔离** - 某一行失败不影响其他行  

---

## 缺点

⚠️ **慢** - 逐行处理，不能并行  
⚠️ **节点多** - 工作流比较复杂  

---

## 测试步骤

1. **小范围测试**：`num_rows: 2`
2. **检查飞书表格**：C、D 列是否正确填充
3. **查看执行日志**：检查 HTTP 请求和响应
4. **扩大范围**：确认无误后增加 `num_rows`

---

## 变量引用速查

```yaml
# 起始行号 + 当前索引 = 实际行号
current_row = {{Start.start_row}} + {{index}}

# 当前行的视频 URL（第一列）
video_url = {{row_data[0]}}

# HTTP 响应
status = {{response.status}}
data = {{response.data}}

# 写入 Range（动态行号）
range = "C{{current_row}}:D{{current_row}}"
```

---

## 下一步

按这个方案在 Coze 中搭建工作流，不需要使用 Code 节点了！

有问题随时问我。
