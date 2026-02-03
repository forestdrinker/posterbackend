# Coze 步骤 4：Code 节点配置说明

## 节点信息

**节点类型**: Code（代码）  
**节点名称**: 批量处理视频（可自定义）  
**代码文件**: `coze_step4_batch_process.py`

---

## 输入变量配置

在 Coze Code 节点的「输入」部分，添加以下变量：

| 变量名             | 类型   | 值                      | 说明                     |
| ------------------ | ------ | ----------------------- | ------------------------ |
| `read_rows_output` | Object | `{{read_rows.data}}`    | read_rows 节点的输出数据 |
| `start_row`        | Number | `{{Start.start_row}}`   | 起始行号（通常是 2）     |
| `service_url`      | String | `{{Start.service_url}}` | 处理服务地址             |

### 变量引用格式

```
read_rows_output: {{read_rows.data}}
start_row: {{Start.start_row}}
service_url: {{Start.service_url}}
```

> **注意**: `{{read_rows.data}}` 中的 `read_rows` 是你在步骤 3 中 read_rows 节点的名称，如果你改了名字（如"读取视频列表"），则应该是 `{{读取视频列表.data}}`

---

## 输出变量

Code 节点会返回：

| 变量名    | 类型   | 说明                    |
| --------- | ------ | ----------------------- |
| `results` | String | JSON 格式的处理结果数组 |

### 输出示例

```json
{
  "results": "[{\"row\": 2, \"success\": true, \"text\": \"仿写文案\", \"check\": \"pass\"}, ...]"
}
```

---

## 代码复制步骤

### 1. 打开 coze_step4_batch_process.py

文件位置：`d:\Fengniao\feishudownload\video-text-service\coze_step4_batch_process.py`

### 2. 复制全部代码

选中所有内容（Ctrl+A），复制（Ctrl+C）

### 3. 粘贴到 Coze Code 节点

1. 在 Coze 工作流中添加 **Code** 节点
2. 语言选择：**Python**
3. 粘贴代码到编辑器
4. 配置输入变量（见上方表格）

---

## 关键参数说明

### service_url

你的视频处理服务地址：

```python
# 本地测试（Coze 可能无法访问）
service_url = "http://localhost:8000"

# 服务器部署
service_url = "http://your-server-ip:8000"

# 内网穿透（推荐测试时用）
service_url = "https://xxxx.ngrok.io"
```

### start_row

数据起始行号：
- 如果第 1 行是表头，`start_row = 2`
- 如果没有表头，`start_row = 1`

### timeout

代码中设置了 600 秒（10 分钟）超时：

```python
timeout=600  # 可根据视频大小调整
```

---

## 预期行为

### 处理流程

```
1. 读取 read_rows 返回的视频数据
2. 遍历每一行：
   a. 提取视频 URL
   b. 调用后端服务 POST /process_video
   c. 收集处理结果
3. 返回所有结果（JSON 字符串）
```

### 日志输出

代码会在 Coze 日志中输出：

```
开始批量处理，起始行: 2
服务地址: http://localhost:8000
读取到 5 行数据
第 2 行: 处理 https://example.com/v1.mp4...
  ✅ 成功: pass
第 3 行: 处理 https://example.com/v2.mp4...
  ✅ 成功: review
...
处理完成！成功: 4/5
```

---

## 错误处理

代码包含完善的错误处理：

| 错误类型  | 处理方式           | 返回状态                                   |
| --------- | ------------------ | ------------------------------------------ |
| 空 URL    | 跳过，标记 skip    | `{success: false, check: "skip"}`          |
| HTTP 错误 | 捕获，记录错误信息 | `{success: false, check: "error"}`         |
| 超时      | 10分钟后超时       | `{success: false, text: "错误: 超时"}`     |
| 连接失败  | 无法连接服务器     | `{success: false, text: "错误: 连接失败"}` |
| 其他异常  | 捕获所有异常       | `{success: false, text: "异常: ..."}`      |

---

## 测试建议

### 1. 先测试小批量

```yaml
start_row: 2
num_rows: 2  # 只测试 2 行
```

### 2. 检查日志

在 Coze 执行日志中查看：
- 是否成功连接服务
- 每行的处理状态
- 最终成功/失败统计

### 3. 验证输出

检查 `results` 输出是否符合预期格式

---

## 常见问题

### Q: 显示"无法连接到服务器"

A: 检查：
1. 服务是否运行：`curl http://localhost:8000/health`
2. 如果 Coze 在云端，需要公网地址
3. 使用 ngrok 内网穿透

### Q: 处理超时

A: 
1. 增加 timeout：`timeout=1200`（20分钟）
2. 减少批量大小
3. 优化视频文件大小

### Q: row_index 不对

A: 确认代码中：
```python
row_index = start_row + i  # 正确
```

### Q: 输出格式错误

A: 确保返回的是：
```python
return {"results": json.dumps(results, ensure_ascii=False)}
```

---

## 下一步

配置完成后，继续**步骤 5**：解析结果并写回飞书表格

参考文件：`coze_step5_write_back.py`（即将创建）
