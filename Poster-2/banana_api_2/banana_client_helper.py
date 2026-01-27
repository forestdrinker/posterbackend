
import requests
import time
import uuid
import logging

logger = logging.getLogger(__name__)

class BananaClient:
    def __init__(self, api_key, api_url="https://api.apimart.ai/v1/images/generations"):
        self.api_key = api_key
        self.api_url = api_url

    def generate_image(self, prompt, size="9:16", resolution="4K", image_url=None):
        """
        Submits an image generation task and waits for completion.
        Returns the URL of the generated image or None if failed.
        """
        if not self.api_key:
            logger.error("BananaClient: API Key is missing.")
            return None

        # 1. Submit Task
        task_id = str(uuid.uuid4())[:8]
        payload = {
            "model": "gemini-3-pro-image-preview",
            "prompt": prompt,
            "size": size,
            "n": 1,
            "resolution": resolution
        }
        if image_url:
            payload["image_urls"] = [{"url": image_url}]

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        try:
            print(f"🍌 [Banana API] Submitting task {task_id}...")
            response = requests.post(self.api_url, json=payload, headers=headers, timeout=60, verify=False)
            result = response.json()
            
            if "code" in result and result["code"] == 200:
                api_task_id = result['data'][0]['task_id']
                print(f"🍌 [Banana API] Task submitted. API ID: {api_task_id}")
                return self._poll_result(api_task_id, headers)
            else:
                print(f"🍌 [Banana API] Submission failed: {result}")
                return None

        except Exception as e:
            print(f"🍌 [Banana API] Exception during submission: {e}")
            return None

    def _poll_result(self, api_task_id, headers):
        query_url = f"https://api.apimart.ai/v1/tasks/{api_task_id}"
        max_retries = 60
        retry_interval = 5

        for i in range(max_retries):
            try:
                response = requests.get(query_url, headers=headers, timeout=60, verify=False)
                data = response.json()
                
                if "data" in data:
                    status = data["data"].get("status")
                    progress = data["data"].get("progress", 0)
                    # print(f"🍌 [Banana API] Progress: {progress}% Status: {status}")

                    if status == "completed":
                        images = data["data"]["result"]["images"]
                        if images and len(images) > 0:
                            final_url = images[0].get("url")
                            if isinstance(final_url, list):
                                final_url = final_url[0]
                            print(f"🍌 [Banana API] Generation success! URL: {final_url[:50]}...")
                            return final_url
                    elif status == "failed":
                        print(f"🍌 [Banana API] Task failed remotely.")
                        return None
                
                time.sleep(retry_interval)
            except Exception as e:
                print(f"🍌 [Banana API] Polling error: {e}")
                time.sleep(retry_interval)
        
        print("🍌 [Banana API] Polling timed out.")
        return None
