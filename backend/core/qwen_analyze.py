"""Vision LLM API — analyze image and return structured prompt data."""
import base64
import json
import os
import re
import requests

ANALYSIS_PROMPT = """你是专业图片分析专家，对任意图片进行逆向推理，严格遵循以下规则并输出标准JSON：

## 执行规则
1. 必须优先填写 scenario、scenario_confidence；
2. 按图片类型匹配填充：人像填 portrait_detail、漫画填 manga_detail、商业设计填 commercial_detail、风景填 landscape_detail，其余模块保留空结构；
3. 所有字段禁止留空、禁止使用null，无法判断填空字符串""、数值填0、布尔填false；
4. 色彩相关描述只用英文颜色名，其余文案全部用中文；
5. color_palette 固定提取画面3～5个主色英文；
6. 人像模块中 expression_intensity 仅填写1-5之间整数。

## 纯开放空白JSON模板（无任何示例文案，直接填充即可）
{
  "scenario": "",
  "scenario_confidence": "",
  "layout_type": "",
  "panel_count": 0,
  "styles": "",
  "characters": "",
  "expressions": "",
  "clothing": {
    "tops": "",
    "bottoms": "",
    "shoes": "",
    "hosiery": "",
    "bare": "",
    "accessories": ""
  },
  "details": {
    "skin": "",
    "tattoo": "",
    "hair": "",
    "body": ""
  },
  "props": "",
  "poses": "",
  "composition": {
    "angle": "",
    "framing": "",
    "lens": "",
    "layout": "",
    "rule": ""
  },
  "scenes": "",
  "lighting": "",
  "face_shape": "",
  "eye_type": "",
  "nose_type": "",
  "lip_type": "",
  "eyebrow_type": "",
  "primary_style": "",
  "secondary_styles": [],
  "rendering": "",
  "color_palette": [],
  "dominant_color": "",
  "color_temp": "",
  "saturation": "",
  "contrast": "",
  "color_scheme": "",
  "focal_length": "",
  "aperture": "",
  "dof": "",
  "bokeh": "",
  "resolution": "",
  "sharpness": "",
  "noise": "",
  "artifacts": "",
  "portrait_detail": {
    "gender": "",
    "age_group": "",
    "ethnicity_guess": "",
    "skin_tone": "",
    "face_visibility": "",
    "expression": "",
    "expression_intensity": 0,
    "eye_contact": "",
    "face_shape": "",
    "eye_type": "",
    "body_framing": "",
    "gaze_direction": "",
    "pose": "",
    "outfit_style": "",
    "outfit_formality": "",
    "makeup_visible": "",
    "hair_color": "",
    "hair_length": "",
    "hair_texture": "",
    "bg_type": "",
    "lighting_type": "",
    "lighting_intensity": "",
    "shot_type": "",
    "camera_angle": "",
    "dof": "",
    "bokeh_quality": ""
  },
  "manga_detail": {
    "art_style": "",
    "era": "",
    "coloring": "",
    "sub_style": "",
    "line_style": "",
    "line_weight_variant": "",
    "character_count": 0,
    "character_type": [],
    "chibi_ratio": "",
    "eye_style": "",
    "nose_style": "",
    "panel_layout": "",
    "composition_type": "",
    "color_palette": [],
    "saturation_level": ""
  },
  "commercial_detail": {
    "design_type": "",
    "industry": "",
    "product_count": 0,
    "product_focus": "",
    "product_state": "",
    "bg_type": "",
    "text_role": "",
    "color_scheme": "",
    "palette": [],
    "dominant_color": "",
    "color_temp": "",
    "composition": "",
    "shot_distance": "",
    "perspective": "",
    "resolution_quality": "",
    "retouching_level": "",
    "lighting_setup": ""
  },
  "landscape_detail": {
    "scene_category": "",
    "natural_element": "",
    "urban_element": "",
    "time_of_day": "",
    "season": "",
    "weather": "",
    "atmosphere": "",
    "palette": [],
    "dominant_color": "",
    "saturation": "",
    "contrast": "",
    "color_temp_guess": 0,
    "aspect_ratio_guess": "",
    "shot_type": "",
    "horizon_position": "",
    "composition_rule": "",
    "light_source": "",
    "light_direction": "",
    "shadows_length": ""
  }
}"""


# Default fallback values (used when config file not available)
DEFAULT_MODEL = "glm-4v-flash"
DEFAULT_BASE_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"


def _detect_config_path() -> str:
    """Resolve qwen_config.json relative to this file's location."""
    return os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "qwen_config.json")


def classify_genre(analysis: dict) -> str:
    """Classify image genre from AI analysis data.

    Priority: 1) AI's explicit scenario field, 2) keyword heuristics.
    Returns one of: anime, portrait, landscape, commercial, illustration, unclassified
    """
    # 1. Trust AI's explicit scenario classification when present
    scenario = (analysis.get("scenario", "") or "").strip()
    scenario_map = {
        "人像": "portrait", "肖像": "portrait", "写真": "portrait",
        "漫画": "anime", "动漫": "anime",
        "风景": "landscape", "风光": "landscape", "景色": "landscape",
        "商业设计": "commercial", "海报": "commercial", "广告": "commercial",
    }
    if scenario in scenario_map:
        return scenario_map[scenario]

    styles = (analysis.get("styles", "") or "").lower()
    characters = (analysis.get("characters", "") or "").strip()
    scenes = (analysis.get("scenes", "") or "").strip()
    composition = analysis.get("composition", {}) or {}
    if isinstance(composition, dict):
        comp_text = " ".join(v for v in composition.values() if isinstance(v, str)).lower()
    else:
        comp_text = str(composition).lower()

    # 2. Anime detection
    anime_keywords = ["anime", "manga", "cel shading", "anime style", "manhwa",
                      "cartoon", "日系", "动漫", "二次元", "chibi", "kawaii"]
    if any(k in styles for k in anime_keywords):
        return "anime"

    # 3. Portrait detection (realistic human faces)
    face_keywords = ["face", "portrait", "headshot", "bust", "close-up of face",
                     "facial", "person", "woman", "man", "girl", "boy", "human"]
    has_face = any(k in styles for k in face_keywords) or bool(characters)
    if has_face and "photograph" in styles:
        return "portrait"
    if has_face and "realistic" in styles:
        return "portrait"
    if has_face and characters and not any(k in styles for k in ["fantasy", "magical", "concept"]):
        return "portrait"

    # 4. Commercial detection
    commercial_keywords = ["product", "ui", "ux", "interface", "dashboard", "poster",
                           "typography", "logo", "packaging", "advertisement", "commercial",
                           "白底", "电商", "海报", "产品"]
    if any(k in comp_text for k in commercial_keywords):
        return "commercial"
    if any(k in styles for k in ["minimalist", "corporate", "branding"]):
        return "commercial"

    # 5. Landscape detection
    landscape_keywords = ["landscape", "scenery", "nature", "mountain", "forest", "ocean",
                          "cityscape", "skyline", "sunset", "sunrise", "aerial view",
                          "风景", "自然", "城市", "街景"]
    if scenes:
        return "landscape"
    if any(k in styles for k in landscape_keywords):
        return "landscape"
    if "wide" in styles or "panorama" in styles:
        return "landscape"

    # 6. Fallback: illustration
    illustration_keywords = ["illustration", "digital art", "concept art", "fantasy",
                             "magical", "painting", "artwork", "插画", "绘画"]
    if any(k in styles for k in illustration_keywords):
        return "illustration"

    return "unclassified"


def categorize_scenario(genre: str, analysis: dict) -> str:
    """Determine the scenario type from genre and analysis content.

    Scenario is more specific than genre:
    - anime with clear panel structure → "漫画"
    - anime with character focus → "人像" (or keep anime)
    - portrait → "人像"
    - landscape → "风景"
    - commercial → "商业设计"
    """
    composition = analysis.get("composition", {}) or {}
    if isinstance(composition, dict):
        layout = composition.get("layout", "")
        framing = (composition.get("framing", "") or "").lower()
    else:
        layout = ""
        framing = ""

    # Multi-panel detection
    if any(k in layout for k in ["格", "panel", "multi", "storyboard"]):
        return "漫画"
    if "comic" in analysis.get("styles", "").lower():
        return "漫画"

    # Map genre to scenario
    genre_map = {
        "anime": "人像",
        "portrait": "人像",
        "landscape": "风景",
        "commercial": "商业设计",
        "illustration": "人像",
    }
    return genre_map.get(genre, "UNKNOWN")


def _build_parse_result(analysis: dict, genre: str, scenario: str,
                         parse_model: str = "") -> dict:
    """Build the standardized v2.0 parse_result JSON from analysis data."""
    from datetime import datetime

    # Map confidence: string ("high"/"medium"/"low") or numeric (0.0-1.0)
    raw_conf = analysis.get("scenario_confidence", "medium")
    if isinstance(raw_conf, (int, float)):
        confidence = max(0.0, min(1.0, float(raw_conf)))
    else:
        conf_map = {"high": 0.9, "medium": 0.7, "low": 0.4}
        confidence = conf_map.get(str(raw_conf).lower(), 0.5)

    # Build panels array from individual panel fields
    panels = []
    for i in range(1, 5):
        content = analysis.get(f"panel_{i}_content", "")
        if content and content.strip():
            panels.append({"panel_number": i, "content": content, "description": content})

    # Build scenario_detail with the matching detail block
    scenario_detail = {"type": scenario}
    if scenario == "人像" and "portrait_detail" in analysis:
        scenario_detail["portrait"] = analysis["portrait_detail"]
    elif scenario == "漫画" and "manga_detail" in analysis:
        scenario_detail["manga"] = analysis["manga_detail"]
    elif scenario == "风景" and "landscape_detail" in analysis:
        scenario_detail["landscape"] = analysis["landscape_detail"]
    elif scenario == "商业设计" and "commercial_detail" in analysis:
        scenario_detail["commercial"] = analysis["commercial_detail"]

    # Build style_meta
    secondary = analysis.get("secondary_styles", [])
    if isinstance(secondary, list):
        secondary_styles = secondary
    elif isinstance(secondary, str) and secondary.strip():
        secondary_styles = [s.strip() for s in secondary.split(",") if s.strip()]
    else:
        secondary_styles = []

    # Build lens info
    lens = {
        "focal_length": analysis.get("focal_length", ""),
        "aperture": analysis.get("aperture", ""),
        "dof": analysis.get("dof", ""),
        "bokeh": analysis.get("bokeh", ""),
    }

    # Build quality info
    quality = {
        "resolution": analysis.get("resolution", ""),
        "sharpness": analysis.get("sharpness", ""),
        "noise": analysis.get("noise", ""),
        "artifacts": analysis.get("artifacts", ""),
    }

    # Build color info
    color = {
        "palette": analysis.get("color_palette", []),
        "dominant": analysis.get("dominant_color", ""),
        "temperature": analysis.get("color_temp", ""),
        "saturation": analysis.get("saturation", ""),
        "contrast": analysis.get("contrast", ""),
        "scheme": analysis.get("color_scheme", ""),
    }

    return {
        "classification": {
            "genre": genre,
            "category": "",
            "scenario": scenario,
            "scenario_confidence": confidence,
            "layout_type": analysis.get("layout_type", ""),
            "panel_count": analysis.get("panel_count", 1),
            "sub_tags": [],
        },
        "styles": analysis.get("styles", ""),
        "characters": analysis.get("characters", ""),
        "expressions": analysis.get("expressions", ""),
        "clothing": analysis.get("clothing", {}),
        "details": analysis.get("details", {}),
        "props": analysis.get("props", ""),
        "poses": analysis.get("poses", ""),
        "composition": analysis.get("composition", {}),
        "scenes": analysis.get("scenes", ""),
        "lighting": analysis.get("lighting", ""),
        "text_content": analysis.get("text_content", ""),
        "text_role": analysis.get("text_role", ""),
        "scenario_detail": scenario_detail,
        # 人工输入字段（AI 不填充，保留骨架供手动编辑）
        "generation_params": {},
        "prompt": {"positive": "", "negative": ""},
        "style_meta": {
            "primary": analysis.get("primary_style", ""),
            "secondary": secondary_styles,
            "rendering": analysis.get("rendering", ""),
        },
        "color": color,
        "lens": lens,
        "quality": quality,
        "references": [],
        "version_history": [],
        "panels": panels,
        "story_flow": analysis.get("story_flow", ""),
        "parse_meta": {
            "parse_version": "2.0",
            "parse_time": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            "parse_model": parse_model,
            "parse_mode": "auto",
            "tenant_id": "",
            "source": "ai_generated",
        },
    }


def _build_subject(analysis: dict) -> str:
    """Generate a subject slug from analysis data for storage naming."""
    chars = (analysis.get("characters", "") or "").strip()
    if chars:
        words = chars.split()[:3]
        slug = "-".join(w.strip(".,;:!?\"").lower() for w in words if len(w) > 2)
        if slug:
            return slug[:20]
    scene = (analysis.get("scenes", "") or "").strip()
    if scene:
        words = scene.split()[:2]
        slug = "-".join(w.strip(".,;:!?\"").lower() for w in words if len(w) > 2)
        if slug:
            return slug[:20]
    return "untitled"


def analyze_image(image_path: str, api_key: str,
                  base_url: str | None = None, model: str | None = None) -> dict:
    """Send image to Vision LLM API and return structured analysis.

    Args:
        image_path: Path to the image file on disk.
        api_key: API key for authentication.
        base_url: Full API endpoint URL. Falls back to config file then DEFAULT_BASE_URL.
        model: Model name. Falls back to config "vision_model" then DEFAULT_MODEL.
    """
    if not api_key:
        return {"success": False, "error": "API key 未配置"}

    # Resolve base_url and model: param > config file > default
    if not base_url or not model:
        cfg_path = _detect_config_path()
        if os.path.exists(cfg_path):
            try:
                with open(cfg_path, encoding="utf-8") as f:
                    cfg = json.load(f)
                if not base_url:
                    base_url = cfg.get("base_url", "")
                if not model:
                    model = cfg.get("vision_model") or cfg.get("model", "")
            except (json.JSONDecodeError, OSError):
                pass
    if not base_url:
        base_url = DEFAULT_BASE_URL
    if not model:
        model = DEFAULT_MODEL

    try:
        with open(image_path, "rb") as f:
            image_data = base64.b64encode(f.read()).decode("utf-8")
    except FileNotFoundError:
        return {"success": False, "error": f"图片不存在: {image_path}"}

    ext = image_path.rsplit(".", 1)[-1].lower()
    mime_map = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
                "webp": "image/webp", "bmp": "image/bmp", "gif": "image/gif"}
    mime_type = mime_map.get(ext, "image/png")

    prompt = ANALYSIS_PROMPT

    payload = {
        "model": model,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{image_data}"}}
            ]
        }],
        "max_tokens": 1024,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(base_url, headers=headers, json=payload, timeout=120)
        resp.raise_for_status()
        result = resp.json()
    except requests.exceptions.Timeout:
        return {"success": False, "error": "API 请求超时"}
    except requests.exceptions.HTTPError as e:
        status = e.response.status_code
        detail = e.response.text[:300] if e.response.text else ""
        if status == 401:
            return {"success": False, "error": "API key 无效"}
        if status == 429:
            return {"success": False, "error": "API 配额不足，请检查额度"}
        return {"success": False, "error": f"API 错误 ({status}): {detail}"}
    except Exception as e:
        return {"success": False, "error": f"请求失败: {str(e)}"}

    # Extract text from response
    try:
        text = result["choices"][0]["message"]["content"]
    except (KeyError, IndexError):
        error_msg = result.get("error", {}).get("message", "未知错误")
        return {"success": False, "error": f"模型返回异常: {error_msg}"}

    # Parse JSON from response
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
