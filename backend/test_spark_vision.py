"""Test Spark MaaS vision with astron-code-latest"""
import base64, json, requests, sys
sys.stdout.reconfigure(encoding='utf-8')

API_KEY = "5c48418663adaa89da8d63940f329c23:NzIzYzJiMjhjMTgzOTMxYTAxMDc5MmQ4"
URL = "https://maas-coding-api.cn-huabei-1.xf-yun.com/v2/chat/completions"

# Load and compress image to smaller size
from PIL import Image
import io

img_path = "c:/Users/GWEI/Desktop/project_AI_Animate (1)/backend/data/uploads/20260430144154344658_69eb806c2096d9fee7cc1568_20260424144838.png"
img = Image.open(img_path)
img.thumbnail((512, 512))
if img.mode in ("RGBA", "P"):
    img = img.convert("RGB")
buf = io.BytesIO()
img.save(buf, format="JPEG", quality=85)
b64 = base64.b64encode(buf.getvalue()).decode()

print(f"Image base64 size: {len(b64)} bytes")

payload = {
    "model": "astron-code-latest",
    "messages": [{
        "role": "user",
        "content": [
            {"type": "text", "text": "Describe this image in 20 words or less"},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}
        ]
    }],
    "max_tokens": 500,
}

try:
    resp = requests.post(
        URL,
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
        json=payload,
        timeout=120,
    )
    print(f"Status: {resp.status_code}")
    d = resp.json()
    print(json.dumps(d, ensure_ascii=False)[:500])
except Exception as e:
    print(f"Error: {e}")
