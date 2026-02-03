# Coze 工作流搭建指南（师父架构版）

> 🚀 **核心思想**：将复杂的“读写闭环”拆分为两个极简的步骤，核心逻辑交给 Python。
> 1. **工作流 A**：只负责**读取**数据并**触发** Python 服务。
> 2. **Python 服务**：负责处理视频，并**直接写回**飞书表格（或者调用工作流 B）。

---

## 方案对比

| 方案                       | 流程                                           | 复杂度       | 稳定性                 |
| -------------------------- | ---------------------------------------------- | ------------ | ---------------------- |
| **旧方案 (单工作流)**      | 读 -> (Code -> Loop -> Write) x N -> 结束      | ⭐⭐⭐⭐⭐ (极高) | ❌ 容易超时，配置极繁琐 |
| **师父方案 (双流/Python)** | **WebHook 触发 -> Python 处理 -> Python 写回** | ⭐ (极低)     | ✅ 极其稳定，完全异步   |

---

## 🛠️ 第一步：搭建「读取触发」工作流

这个工作流非常简单，只有 3 个节点。

### 1. 节点一：Start
- **添加参数**：
    - `start_row`: Number (默认 2)
    - `service_url`: String (你的服务地址)
    - `spreadsheet_token`: String (表格 Token)
    - `sheet_id`: String (子表 ID)

### 2. 节点二：read_rows (飞书插件)
- **选择插件**：Feishu Sheets -> read_rows
- **配置**：
    - `spreadsheet_token`: `{{Start.spreadsheet_token}}`
    - `range`: 填 `{{Start.sheet_id}}!A{{Start.start_row}}:T20` (或者不填 sheet_id，直接 A2:T20)

### 3. 节点三：HTTP Request (直接调用 Python)
**太棒了！我们可以删掉那个复杂的代码节点了！**

- **URL**: `{{Start.service_url}}/process_batch`
- **Method**: `POST`
- **Body**:
    - `read_rows_output`: `{{read_rows}}` (⚠️ **直接选整个对象**)
    - `start_row`: `{{Start.start_row}}`
    - `spreadsheet_token`: `{{Start.spreadsheet_token}}`
    - `sheet_id`: `{{Start.sheet_id}}`

> 💡 **原理**：我们现在的 Python 后端已经足够智能（`/process_batch`），它可以直接接收飞书表格的原始数据，自己解析、自己循环、自己写回。Coze 只需要负责把数据“搬”过去就行！

### 4. 节点四：End
- **输出**：`{{HTTP Request.data}}`

### 4. 节点四：End
- **输出**：`{{Code.details}}`

---

## 🛠️ 第二步：Python 全栈处理 (已实现)

不需要搭建“写回工作流”，因为 Python 代码里已经集成了直接写回飞书的功能！

### 为什么不用“写回工作流”？
因为让 Python 调用 Coze 的写回工作流，相当于：
`Python -> Coze API -> Coze 节点 -> 飞书 API` (多绕了一大圈)

直接用 Python 写回：
`Python -> 飞书 API` (直达！)

### 你的 Python 端准备工作
1. 获取飞书 **App ID** 和 **App Secret**。
2. 填入 `.env` 文件。
3. 确保飞书应用开启了 **“电子表格”** 权限。

---

## 附：如果你执意要搭建「写回工作流」 (不推荐)

如果你不想让 Python 写回，想让 Coze 写回，可以搭建第二个工作流：

### 1. Start 节点
- 参数：`row_index`, `text`, `check_result`

### 2. write_single_range 节点
- **token**: 此处需要硬编码或传参
- **range**: `"C" + {{Start.row_index}} + ":D" + {{Start.row_index}}`
- **values**: `[[{{Start.text}}, {{Start.check_result}}]]`

### 3. End 节点

> ⚠️ **警告**：这样做需要 Python 在处理完每个视频后，反过来调用 Coze API，这会显著增加系统延迟和出错概率。推荐使用 **Python 直接写回**。
