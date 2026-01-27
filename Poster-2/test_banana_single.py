
import sys
import os

# Add banana_api_2 to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'banana_api_2'))
from banana_client_helper import BananaClient
from config_manager import config_manager

def main():
    print("🍌 Testing Banana API Integration...")
    
    # 1. Check Config
    api_key = config_manager.get_api_key()
    if not api_key:
        print("❌ Error: No API Key found.")
        return
    print(f"✅ Found API Key: {api_key[:5]}...")

    client = BananaClient(api_key=api_key)

    # 2. Generate
    prompt = "A futuristic city with red neon lights, cyberpunk style, 9:16 aspect ratio."
    print(f"🍌 Generating image with prompt: {prompt}")
    
    url = client.generate_image(prompt, size="9:16")
    
    if url:
        print(f"✅ Success! Image URL: {url}")
    else:
        print("❌ Generation failed.")

if __name__ == "__main__":
    main()
