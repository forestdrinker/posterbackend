# Coze 工作流配置指南 (客户端触发模式)

本指南详细说明了如何配置两个轻量级 Coze 工作流，分别用于**读取数据**和**写回数据**。
这套方案的核心思想是：**Python 负责逻辑控制和本地处理，Coze 仅作为读写飞书表格的"接口"**。

---

## 🚀 准备工作

在配置之前，请准备好你的飞书表格信息：
1.  **Spreadsheet Token (表格 Token)**: 打开你的飞书表格，链接中 `/sheets/` 后面的一串字符（例如：`shtcnxxxxxxxxxxxx`）。
2.  **Sheet ID (工作表名称)**: 表格底部的页签名称，默认为 `Sheet1`，或者是更复杂的 ID（如 `8Wk2Lq`）。建议重命名为简单的 `Sheet1` 或直接使用页签上的名称。

---

## 1. 读取工作流 (Read Workflow)

**功能**：从表格中批量读取视频链接。

### 节点 1: 开始 (Start)
*   **输入参数**: 不需要添加任何参数。
    *   *说明：也可以添加一个 `limit` 参数来控制读取行数，但为了简单，我们直接在节点里写死范围。*

### 节点 2: 插件 (Plugin) - 飞书电子表格
*   **选择插件**: `Feishu Sheets` (飞书电子表格)
*   **选择工具**: `Read Single Range` (读取单个范围) 或 `Read Range`
*   **参数配置**:
    *   `token`: 填写你的 **Spreadsheet Token** (见准备工作)。
    *   `range`: `Sheet1!A2:A20`
        *   *解释*: `Sheet1` 是页签民；`A` 列假设是视频链接所在列；`2` 代表从第 2 行开始（避开表头）；`20` 代表读到第 20 行。你可以根据需要改成 `A100`。
    *   `value_render_option`: (可选) 选 `FormattedValue` 或留空。
    *   `date_time_render_option`: (可选) 留空。

### 节点 3: 结束 (End)
*   **输出变量**: 设置一个变量名，例如 `table_data`。
*   **变量值**: `{{ReadRange.values}}`
    *   *操作*: 点击输入框后的 **+** 号，选择上一步插件输出的 `values` (或者是 `data`)。
    *   *注意*: 确保选中的是一个**数组 (Array)** 或 **列表 (List)** 类型的数据。

---

### ✅ 验证
点击 "试运行"，如果输出结果是一个包含多个 URL 的列表（例如 `[["http://..."], ["http://..."]]`），记录下浏览地址栏中的 **Workflow ID**，填入本地 `.env` 的 `COZE_WORKFLOW_ID`。

---

## 2. 写回工作流 (Write Workflow)

**功能**：接收 Python 处理好的文案，精准写入到指定行。

### 节点 1: 开始 (Start)
*   **输入参数** (必须严格一致):
    1.  参数名: `row_number`
        *   类型: `Number` (数字)
        *   描述: 行号
    2.  参数名: `rewrite_text`
        *   类型: `String` (字符串)
        *   描述: 仿写文案

### 节点 2: 插件 (Plugin) - 飞书电子表格
*   **选择插件**: `Feishu Sheets` (飞书电子表格)
*   **选择工具**: `Write Range` (写入范围) 或 `Write to range`
*   **参数配置**:
    *   `token`: 填写你的 **Spreadsheet Token**。
    *   `range`: `Sheet1!C{{row_number}}:C{{row_number}}`
        *   *解释*: 这是动态范围。假设你要把结果写到 **C列**。
        *   *操作*: 在输入框中手动输入 `Sheet1!C`，然后点击 **+** 号引用 Start 节点的 `row_number`，再输入 `:C`，再次引用 `row_number`。
        *   *最终看起来像*: `Sheet1!C<row_number>:C<row_number>`
    *   `values`: `[[{{rewrite_text}}]]`
        *   *重要*: 飞书 API 要求二维数组。
        *   *操作*: 手动输入两个左中括号 `[[`，点击 **+** 号引用 Start 节点的 `rewrite_text`，再输入两个右中括号 `]]`。

### 节点 3: 结束 (End)
*   **输出变量**: `status`
*   **变量值**: `success` (或者引用插件的输出 `code`，只要能结束就行，Python 端主要看 HTTP 200 状态)。

---

### ✅ 验证
点击 "试运行"：
*   `row_number`: 输入 `3`
*   `rewrite_text`: 输入 `测试写入内容`
*   **运行**。
*   检查你的飞书表格，看 **第 3 行 C 列** 是否出现了 "测试写入内容"。
*   如果成功，记录浏览地址栏中的 **Workflow ID**，填入本地 `.env` 的 `COZE_WRITE_WORKFLOW_ID`。
