# Nano Banana 绘画API Python客户端

这是一个用于调用 Nano Banana 绘画API的Python脚本。

## 功能特性

- ✅ 支持流式响应（实时获取进度）
- ✅ 支持轮询方式获取结果
- ✅ 支持所有模型和参数配置
- ✅ 支持参考图（URL或Base64）
- ✅ 完整的错误处理

## 安装

```bash
pip install -r requirements.txt
```

## 配置

1. 复制配置文件模板：
```bash
cp config.example.py config.py
```

2. 编辑 `config.py`，填入你的配置：
```python
# API密钥（必填）
API_KEY = "your-api-key-here"

# 服务器地址
HOST = "https://grsai.dakka.com.cn"  # 或 https://grsaiapi.com

# 默认模型
DEFAULT_MODEL = "nano-banana-fast"

# 默认图片大小
DEFAULT_IMAGE_SIZE = "1K"

# 默认图像比例
DEFAULT_ASPECT_RATIO = "auto"
```

## 使用方法

### 基本使用（使用config.py中的配置）

```python
from nanobanana_api import NanoBananaAPI
import config

# 初始化API客户端（从config.py读取配置）
api = NanoBananaAPI(api_key=config.API_KEY, host=config.HOST)

# 生成图片（使用config.py中的默认配置）
result = api.draw(
    prompt="一只可爱的猫咪在草地上玩耍",
    model=config.DEFAULT_MODEL,
    aspect_ratio=config.DEFAULT_ASPECT_RATIO,
    image_size=config.DEFAULT_IMAGE_SIZE,
    use_stream=config.USE_STREAM
)

# 获取结果
if result.get("status") == "succeeded":
    for item in result.get("results", []):
        print(f"图片URL: {item.get('url')}")
        print(f"描述: {item.get('content', '')}")
```

### 手动指定参数

```python
from nanobanana_api import NanoBananaAPI, Model, AspectRatio, ImageSize
import config

api = NanoBananaAPI(api_key=config.API_KEY, host=config.HOST)

# 生成图片（手动指定参数）
result = api.draw(
    prompt="一只可爱的猫咪在草地上玩耍",
    model=Model.FAST,
    aspect_ratio=AspectRatio.SQUARE,
    image_size=ImageSize.SIZE_1K,
    use_stream=True
)
```

### 轮询方式

```python
# 使用轮询方式（适合长时间任务）
result = api.draw(
    prompt="一幅美丽的山水画",
    model=Model.PRO,
    webhook="-1",  # 使用"-1"获取id后轮询
    use_stream=False,
    poll_interval=2.0  # 每2秒轮询一次
)
```

### 带参考图

```python
# 使用参考图
result = api.draw(
    prompt="将这张图片转换为卡通风格",
    model=Model.PRO_VIP,
    urls=["https://example.com/reference.png"],
    use_stream=True
)
```

### 手动查询结果

```python
# 如果已有任务ID，可以直接查询
result = api.get_result(task_id="your-task-id")
```

## 支持的模型

- `Model.FAST` - nano-banana-fast
- `Model.STANDARD` - nano-banana
- `Model.PRO` - nano-banana-pro
- `Model.PRO_VT` - nano-banana-pro-vt
- `Model.PRO_CL` - nano-banana-pro-cl
- `Model.PRO_VIP` - nano-banana-pro-vip
- `Model.PRO_4K_VIP` - nano-banana-pro-4k-vip

## 支持的图像比例

- `AspectRatio.AUTO` - 自动
- `AspectRatio.SQUARE` - 1:1
- `AspectRatio.LANDSCAPE_16_9` - 16:9
- `AspectRatio.PORTRAIT_9_16` - 9:16
- `AspectRatio.LANDSCAPE_4_3` - 4:3
- `AspectRatio.PORTRAIT_3_4` - 3:4
- `AspectRatio.LANDSCAPE_3_2` - 3:2
- `AspectRatio.PORTRAIT_2_3` - 2:3
- `AspectRatio.LANDSCAPE_5_4` - 5:4
- `AspectRatio.PORTRAIT_4_5` - 4:5
- `AspectRatio.ULTRAWIDE_21_9` - 21:9

## 支持的图像大小

- `ImageSize.SIZE_1K` - 1K
- `ImageSize.SIZE_2K` - 2K
- `ImageSize.SIZE_4K` - 4K

## 参数说明

### draw() 方法参数

- `prompt` (必填): 提示词
- `model` (必填): 模型名称，使用 `Model` 枚举
- `aspect_ratio` (选填): 图像比例，默认 `AspectRatio.AUTO`
- `image_size` (选填): 图像大小，默认 `ImageSize.SIZE_1K`
- `urls` (选填): 参考图URL列表
- `webhook` (选填): 回调地址，如果填 `"-1"` 则立即返回id用于轮询
- `shut_progress` (选填): 关闭进度回复，默认 `False`
- `use_stream` (选填): 是否使用流式响应，默认 `True`
- `poll_interval` (选填): 轮询间隔（秒），默认 `2.0`

## 运行示例

```bash
python nanobanana_api.py
```

**重要提示**：运行前请确保已创建并配置 `config.py` 文件（参考上面的配置步骤）。

## 注意事项

1. API密钥需要替换为你的实际密钥
2. 图片URL有效期为2小时
3. 分辨率越高，生成时间越长
4. 如果使用轮询方式，建议根据任务复杂度调整 `poll_interval`
5. 流式响应方式可以实时看到进度，推荐使用

## 错误处理

脚本包含完整的错误处理：
- API错误会抛出异常并显示错误信息
- 任务失败会显示失败原因
- 轮询超时会提示手动查询

## 许可证

MIT License

