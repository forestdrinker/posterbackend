# Coze 节点英文名称对照表

## 常用节点

| 中文名称 | 英文名称         | 说明                           |
| -------- | ---------------- | ------------------------------ |
| 开始     | **Start**        | 工作流起始节点，定义输入变量   |
| 结束     | **End**          | 工作流结束节点                 |
| 代码     | **Code**         | Python/JavaScript 代码执行节点 |
| 循环     | **Loop**         | 遍历数组/列表的循环节点        |
| 条件分支 | **If-Else**      | 条件判断分支节点               |
| 变量设置 | **Set Variable** | 设置或更新变量                 |

## 飞书相关节点

| 中文名称                | 英文名称                             | 说明                     |
| ----------------------- | ------------------------------------ | ------------------------ |
| 飞书电子表格 - 读取范围 | **Feishu Spreadsheet - Read Range**  | 读取指定范围的单元格数据 |
| 飞书电子表格 - 写入范围 | **Feishu Spreadsheet - Write Range** | 写入数据到指定范围       |
| 飞书电子表格 - 新增记录 | **Feishu Spreadsheet - Add Record**  | 在表格末尾添加新行       |
| 飞书文档 - 读取         | **Feishu Doc - Read**                | 读取飞书文档内容         |
| 飞书消息 - 发送         | **Feishu Message - Send**            | 发送飞书消息             |

## HTTP 相关节点

| 中文名称  | 英文名称         | 说明           |
| --------- | ---------------- | -------------- |
| HTTP 请求 | **HTTP Request** | 发送 HTTP 请求 |
| API 调用  | **API Call**     | 调用第三方 API |

## 数据处理节点

| 中文名称  | 英文名称             | 说明                     |
| --------- | -------------------- | ------------------------ |
| JSON 解析 | **JSON Parse**       | 解析 JSON 字符串         |
| JSON 生成 | **JSON Stringify**   | 生成 JSON 字符串         |
| 文本处理  | **Text Processing**  | 文本操作（拼接、分割等） |
| 数组操作  | **Array Operations** | 数组处理（过滤、映射等） |

---

## 本项目使用的节点

### 1. Start（开始）
```yaml
输入变量:
  - spreadsheet_token: String
  - sheet_id: String  
  - start_row: Number
  - end_row: Number
  - service_url: String
```

### 2. Feishu Spreadsheet - Read Range（飞书电子表格 - 读取范围）
```yaml
配置:
  spreadsheet_token: {{Start.spreadsheet_token}}
  sheet_id: {{Start.sheet_id}}
  range: "A{{Start.start_row}}:B{{Start.end_row}}"
输出:
  output: JSON 格式的表格数据
```

### 3. Code（代码）- 批量处理
```yaml
输入变量:
  - video_data_json: {{Read Range.output}}
  - start_row: {{Start.start_row}}
  - service_url: {{Start.service_url}}
输出:
  - results: JSON 字符串
```

### 4. Code（代码）- 解析结果
```yaml
输入变量:
  - results_json: {{批量处理.results}}
  - spreadsheet_token: {{Start.spreadsheet_token}}
  - sheet_id: {{Start.sheet_id}}
输出:
  - write_tasks: 写入任务列表
```

### 5. Loop（循环）
```yaml
循环数据: {{解析结果.write_tasks}}
循环变量名: item
```

### 6. Feishu Spreadsheet - Write Range（飞书电子表格 - 写入范围）
```yaml
配置:
  spreadsheet_token: {{Start.spreadsheet_token}}
  sheet_id: {{Start.sheet_id}}
  range: {{item.range}}
  values: {{item.values}}
```

---

## 快速搜索技巧

在 Coze 节点面板中：
1. 搜索 `Feishu` - 找到所有飞书相关节点
2. 搜索 `Spreadsheet` - 找到电子表格节点
3. 搜索 `Code` - 找到代码节点
4. 搜索 `Loop` - 找到循环节点

---

## 节点配置要点

### ✅ 正确的变量引用格式
```
{{节点名称.输出变量名}}
{{Start.spreadsheet_token}}
{{Read Range.output}}
```

### ✅ Range 格式
```
A1:B10        # 读取 A1 到 B10
C2:D2         # 写入 C2 到 D2
A{{row}}:B{{row}}  # 动态行号
```

### ✅ Values 格式（写入范围）
```python
# 必须是二维数组
[[value1, value2]]           # 正确
[["文案", "pass"]]           # 正确
["文案", "pass"]             # 错误！
```

---

## 常见错误

| 错误         | 原因                | 解决                   |
| ------------ | ------------------- | ---------------------- |
| 找不到节点   | 节点名称搜索错误    | 用英文名搜索           |
| 变量引用失败 | 格式错误            | 使用 `{{节点.变量}}`   |
| Range 无效   | 格式不对            | 检查是否 `A1:B10` 格式 |
| 写入失败     | values 不是二维数组 | 改为 `[[val1, val2]]`  |
