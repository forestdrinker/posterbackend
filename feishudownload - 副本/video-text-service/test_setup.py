"""
简单测试 - 不依赖 dotenv
"""
print("\n视频转文案服务 - 环境检查")
print("=" * 50)

# 检查 ffmpeg
print("\n=== ffmpeg 检查 ===")
import subprocess
try:
    result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True, timeout=5)
    version = result.stdout.split('\n')[0]
    print(f"✅ ffmpeg 已安装: {version}")
except FileNotFoundError:
    print("❌ ffmpeg 未安装！")
    print("   安装方法: choco install ffmpeg")
except Exception as e:
    print(f"❌ ffmpeg 检查失败: {e}")

# 检查 Python 模块
print("\n=== Python 模块检查 ===")
modules = ['flask', 'requests', 'ffmpeg']
for mod in modules:
    try:
        __import__(mod)
        print(f"✅ {mod}")
    except ImportError:
        print(f"❌ {mod} - 需要安装")

print("\n=== 配置提醒 ===")
print("⚠️  需要从以下人员获取 API 配置：")
print("   1. DeepSeek API - 问胡超")
print("   2. 质检 API - 问宇德")
print("   3. 静态文件服务器 - 问宇德")
print("\n配置完成后编辑 .env 文件，然后运行: python main.py")
