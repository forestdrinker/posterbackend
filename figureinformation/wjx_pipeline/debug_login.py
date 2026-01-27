"""
Diagnostic script for Selenium login issues.
"""
import time
import sys
import traceback
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

# Add modules path
sys.path.insert(0, str(Path(__file__).parent / 'modules'))
from modules.utils import Config

def debug_login():
    print("="*60)
    print("DIAGNOSTIC: Starting Login Debug")
    print("="*60)
    
    try:
        config = Config()
        print(f"Target URL: {config.LOGIN_URL}")
        print(f"Username: {config.WJX_USERNAME}")
        print(f"Selector (User): {config.SELECTOR_USERNAME}")
        
        # Setup Driver
        print("\n[1] Initializing WebDriver...")
        options = webdriver.ChromeOptions()
        # options.add_argument('--headless') # Keep visible for debug
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        wait = WebDriverWait(driver, 30) # 30s timeout
        
        print("✅ WebDriver initialized")
        
        # Test Connectivity
        print("\n[2] Testing Connectivity (baidu.com)...")
        try:
            driver.get("https://www.baidu.com")
            print(f"✅ Loaded {driver.title}")
        except Exception as e:
            print(f"❌ Connectivity check failed: {e}")
        
        # Load Login Page
        print(f"\n[3] Loading Login Page ({config.LOGIN_URL})...")
        driver.get(config.LOGIN_URL)
        print(f"Page Title: {driver.title}")
        
        # Wait for Username
        print("\n[4] Waiting for Username Input...")
        try:
            username_input = wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, config.SELECTOR_USERNAME))
            )
            print("✅ Username input found")
            username_input.clear()
            username_input.send_keys(config.WJX_USERNAME)
            print("✅ Username entered")
        except Exception as e:
            print(f"❌ Failed to find username input: {e}")
            print("Saving screenshot to debug_failure.png...")
            driver.save_screenshot("debug_failure.png")
            print("Dumping HTML to debug_page.html...")
            with open("debug_page.html", "w", encoding="utf-8") as f:
                f.write(driver.page_source)
            raise
            
        print("\n[5] Waiting for Password Input...")
        password_input = driver.find_element(By.CSS_SELECTOR, config.SELECTOR_PASSWORD)
        password_input.clear()
        password_input.send_keys(config.WJX_PASSWORD)
        print("✅ Password entered")
        
        print("\n[6] Clicking Login...")
        login_btn = driver.find_element(By.CSS_SELECTOR, config.SELECTOR_LOGIN_BTN)
        login_btn.click()
        print("✅ Login button clicked")
        
        print("\n[7] Waiting 10s for observation...")
        time.sleep(10)
        
        print("\n✅ DIAGNOSTIC COMPLETE")
        
    except Exception as e:
        print(f"\n❌ FATAL ERROR: {e}")
        traceback.print_exc()
    finally:
        if 'driver' in locals():
            print("\nClosing browser...")
            driver.quit()

if __name__ == "__main__":
    debug_login()
