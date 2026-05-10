"""Spark (讯飞星火) Vision API via WebSocket — analyze image and return structured prompt data."""
import base64
import hashlib
import hmac
import json
import re
from datetime import datetime
from urllib.parse import urlencode, urlparse

import requests

# Spark Vision WebSocket endpoint
SPARK_URL = "wss://spark-api.xf-yun.com/v2.1/vision"
# HTTP fallback (same auth)
SPARK_HTTP_URL = "https://spark-api.xf-yun.com/v2.1/vision"

PORTRAIT_PROMPT = """You are an expert image prompt analyst. Analyze this image and return ONLY a JSON object with the following structure (no markdown, no explanation, pure JSON only):

{
  "style_tags": "Overall style keywords, comma-separated, e.g. cyberpunk, ink wash, realistic, anime, film grain",
  "subject": "Main subject/character description",
  "scene": "Scene/environment description",
  "lighting": "Lighting and color tone description",
  "composition": {
    "angle": "Camera angle, e.g. low angle, eye level, top down",
    "framing": "Framing, e.g. close-up, medium shot, wide shot",
    "aspect_ratio": "Aspect ratio, e.g. 16:9, 4:3, 1:1, portrait",
    "spatial": "Spatial layout and depth composition"
  },
  "character_details": {
    "expression": "Facial expression description",
    "pose": "Pose and body posture",
    "body_orientation": {
      "head": "Head direction / facing",
      "torso": "Torso orientation",
      "arms": "Arm positions",
      "hips": "Hip orientation",
      "legs": "Leg positions",
      "feet": "Foot / shoe direction"
    }
  },
  "clothing": {
    "tops": "Top / upper garment",
    "bottoms": "Bottom / pants or skirt",
    "dress": "Dress or full-body outfit",
    "outerwear": "Jacket / coat / outer layer",
    "shoes": "Footwear",
    "hosiery": "Stockings / socks — material, transparency, pattern, texture, sheen, fit detail",
    "bare_skin": "Exposed skin areas",
    "accessories": "Jewelry / bags / headwear / other accessories"
  },
  "props": "Handheld items or scene props",
  "effects": "Special effects or atmospheric effects, e.g. smoke, bokeh, particle, glow",
  "quality": {
    "camera": "Camera equipment or shooting method",
    "resolution": "Resolution or quality level",
    "texture": "Image texture quality, e.g. sharp, grainy, soft"
  },
  "negative_prompt": "Things to avoid in the image, e.g. deformed hands, extra limbs, blurry face"
}

Fill ALL fields. Use empty string \"\" for fields that don't apply. Use English keywords suitable for AI image generation prompts."""

DESIGN_PROMPT = """You are an expert design and typography analyst. Analyze this design image and return ONLY a JSON object with the following structure (no markdown, no explanation, pure JSON only):

{
  "design_type": "Type of design, e.g. poster, logo, UI mockup, brochure, packaging, typography",
  "layout": "Overall layout structure, e.g. split vertical, centered focus, grid, asymmetrical, Z-pattern",
  "typography": {
    "font_styles": "Font style descriptions",
    "text_content": "All visible text content in the image, transcribed exactly",
    "text_hierarchy": "Text hierarchy and emphasis",
    "text_effects": "Text treatments, e.g. drop shadow, outline, gradient"
  },
  "color_palette": "Main color scheme",
  "visual_elements": "Key graphic elements",
  "negative_space": "Use of negative / white space",
  "composition_analysis": "Design principles applied",
  "style_tags": "Design style keywords, comma-separated",
  "effects": "Visual effects and filters",
  "quality": {"resolution": "", "rendering": ""}
}

Fill ALL fields. Use empty string \"\" for fields that don't apply."""

PROMPTS = {
    "portrait": PORTRAIT_PROMPT,
    "design": DESIGN_PROMPT,
}


def _build_auth_params(api_key: str) -> dict:
    """Build Spark API authentication parameters.

    The api_key format is: app_id:api_secret
    The api_secret is base64-encoded.
    """
    if ":" not in api_key:
        raise ValueError("API key format should be app_id:api_secret")

    app_id, api_secret_b64 = api_key.split(":", 1)

    # Decode api_secret from base64
    try:
        api_secret = base64.b64decode(api_secret_b64).decode("utf-8")
    except Exception:
        api_secret = api_secret_b64  # use as-is if not valid base64

    # Generate RFC 1123 date
    now = datetime.utcnow()
    date_str = now.strftime("%a, %d %b %Y %H:%M:%S GMT")

    # Build signature string
    host = "spark-api.xf-yun.com"
    signature_origin = f"host: {host}\ndate: {date_str}\nGET /v2.1/vision HTTP/1.1"

    # Sign with HMAC-SHA256
    signature = hmac.new(
        api_secret.encode("utf-8"),
        signature_origin.encode("utf-8"),
        hashlib.sha256
    ).digest()
    signature_b64 = base64.b64encode(signature).decode("utf-8")

    # Build authorization header
    authorization = (
        f'api_key="{app_id}", algorithm="hmac-sha256", '
        f'headers="host date request-line", signature="{signature_b64}"'
    )

    return {
        "app_id": app_id,
        "date": date_str,
        "authorization": base64.b64encode(authorization.encode("utf-8")).decode("utf-8"),
    }


def _call_spark_http(image_base64: str, mime_type: str, api_key: str, mode: str = "portrait") -> dict:
    """Call Spark Vision API via HTTP POST (streaming-compatible endpoint)."""
    auth = _build_auth_params(api_key)
    prompt = PROMPTS.get(mode, PORTRAIT_PROMPT)

    # Build the request body for Spark v2.1 vision API
    payload = {
        "header": {
            "app_id": auth["app_id"],
        },
        "parameter": {
            "chat": {
                "domain": "vision",
                "temperature": 0.3,
                "max_tokens": 2048,
            }
        },
        "payload": {
            "message": {
                "text": [
                    {"role": "user", "content": prompt},
                ]
            }
        }
    }

    # Add image as base64
    payload["payload"]["message"]["text"].append({
        "role": "user",
        "content": json.dumps({
            "image": image_base64,
        })
    })

    headers = {
        "Content-Type": "application/json",
        "Authorization": auth["authorization"],
        "X-Date": auth["date"],
    }

    try:
        resp = requests.post(SPARK_HTTP_URL, headers=headers, json=payload, timeout=120)
        if resp.status_code == 403:
            # Might need websocket, fall back
            return {"success": False, "error": "HTTP API returned 403, websocket required"}
        resp.raise_for_status()
        result = resp.json()
    except requests.exceptions.Timeout:
        return {"success": False, "error": "Spark API 请求超时"}
    except requests.exceptions.HTTPError as e:
        return {"success": False, "error": f"Spark API 错误 ({e.response.status_code}): {e.response.text[:300]}"}
    except Exception as e:
        return {"success": False, "error": f"请求失败: {str(e)}"}

    # Parse response
    try:
        text = result["payload"]["choices"]["text"][0]["content"]
    except (KeyError, IndexError):
        return {"success": False, "error": f"Spark 返回异常: {json.dumps(result, ensure_ascii=False)[:300]}"}

    return _parse_json_response(text)


def _parse_json_response(text: str) -> dict:
    """Parse JSON from Spark response text."""
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        text = "\n".join(l for l in lines if not l.startswith("```"))

    try:
        analysis = json.loads(text)
        return {"success": True, "analysis": analysis, "full_text": text}
    except json.JSONDecodeError:
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            try:
                analysis = json.loads(match.group(0))
                return {"success": True, "analysis": analysis, "full_text": text}
            except json.JSONDecodeError:
                pass
        return {"success": False, "error": "模型返回的不是有效JSON", "full_text": text}


def analyze_image(image_path: str, api_key: str, mode: str = "portrait") -> dict:
    """Send image to Spark Vision API and return structured analysis."""
    if not api_key:
        return {"success": False, "error": "API key 未配置"}

    try:
        with open(image_path, "rb") as f:
            image_data = base64.b64encode(f.read()).decode("utf-8")
    except FileNotFoundError:
        return {"success": False, "error": f"图片不存在: {image_path}"}

    ext = image_path.rsplit(".", 1)[-1].lower()
    mime_map = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
                "webp": "image/webp", "bmp": "image/bmp", "gif": "image/gif"}
    mime_type = mime_map.get(ext, "image/png")

    # Try HTTP first, fall back to WebSocket if needed
    result = _call_spark_http(image_data, mime_type, api_key, mode)

    if not result.get("success") and "websocket required" in result.get("error", ""):
        # WebSocket fallback would go here (TODO if needed)
        return {"success": False, "error": "Spark API 需要 WebSocket 连接，当前仅支持 HTTP 模式。请检查 API key 是否正确。"}

    return result
