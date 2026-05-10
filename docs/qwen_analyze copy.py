"""Vision LLM API — analyze image and return structured prompt data."""
import base64
import json
import os
import re
import requests

ANALYSIS_PROMPT = """你是一位专业的图片分析专家。逆向推理这张图片，返回严格的 JSON（不要 markdown，不要解释）。

始终包含以下通用字段，再根据 scenario 填充对应的场景详情块：

{
  "scenario": "人像" / "漫画" / "商业设计" / "风景" / "UNKNOWN",
  "scenario_confidence": "high" / "medium" / "low",
  "layout_type": "单张插画" / "多格漫画" / "三视图" / "文字排版" / "故事板" / "其他",
  "panel_count": 1,

  "styles": "风格关键词，中文逗号分隔，如：赛博朋克, 水墨, 写实, 日系动漫",
  "characters": "画面主体/人物描述，如：一名银白色长发的年轻女性",
  "expressions": "面部表情描述，如：微笑, 严肃, 冷漠, 惊讶",
  "clothing": {
    "tops": "上身穿搭,如T恤, 衬衫, 连衣裙, 露肩装，如果是连衣裙则描述裙子款式",
    "bottoms": "下装穿搭，如裙子、裤子,如果是连衣裙则在tops中描述裙子款式",
    "shoes": "鞋履",
    "hosiery": "袜子/丝袜 — 材质、透明度、图案",
    "bare": "裸露皮肤区域 — 腿、肩等",
    "accessories": "首饰/头饰/包袋/其他配饰"
  },
  "details": {
    "skin": "皮肤质感、纹理、水润度、光泽度",
    "tattoo": "纹身或身体彩绘",
    "hair": "发型、颜色、质感、光效",
    "body": "身体特征 — 锁骨、青筋、颈纹、下颌线、手指"
  },
  "props": "手持物品或场景道具",
  "poses": "人物姿势和身体动作，如：站立, 坐姿, 回眸, 奔跑, 跳跃, 托腮, 持物",
  "composition": {
    "angle": "拍摄角度：仰视 / 平视 / 俯视 / 鸟瞰 / 荷兰角",
    "framing": "景别：特写 / 近景 / 中景 / 全景 / 远景",
    "lens": "镜头/焦点效果：浅景深 / 广角 / 微距 / 鱼眼",
    "layout": "画面布局：单图 / 二分格 / 三分格 / 四分格 / 多格 / 故事板 / 三视图 / 文字排版",
    "rule": "构图规则：三分法 / 对称 / 引导线 / 黄金螺旋 / 中心构图 / 框架构图 / 对角线 / 无明确规则"
  },
  "scenes": "场景/环境/背景描述",
  "lighting": "光线与色调描述",

  "face_shape": "瓜子脸 / 鹅蛋脸 / 圆脸 / 方脸 / 心形脸 / 长脸 / 菱形脸 / 无法判断",
  "eye_type": "单眼皮 / 双眼皮 / 内双 / 下垂眼 / 上挑眼 / 圆眼 / 细长眼 / 无法判断",
  "nose_type": "高鼻梁 / 小巧 / 圆润 / 宽鼻 / 无法判断",
  "lip_type": "薄唇 / 厚唇 / 微笑唇 / M唇 / 无法判断",
  "eyebrow_type": "柳叶眉 / 一字眉 / 剑眉 / 弯眉 / 粗眉 / 细眉 / 无法判断",

  "primary_style": "整体风格名称，如：水墨风, 赛博朋克, 日系二次元, 写实摄影, 油画风",
  "secondary_styles": ["次要风格1", "次要风格2"],
  "rendering": "渲染方式：赛璐珞 / 厚涂 / 水彩 / 油画 / 素描 / 照片 / 3D渲染 / 像素风",

  "color_palette": ["颜色1", "颜色2", "颜色3"],
  "dominant_color": "画面主色调英文名",
  "color_temp": "冷调 / 暖调 / 中性",
  "saturation": "极高 / 高 / 中 / 低 / 极低",
  "contrast": "极高 / 高 / 中 / 低 / 极低",
  "color_scheme": "配色方案：品牌色 / 极简黑白 / 高饱和撞色 / 莫兰迪 / 金属质感 / 霓虹 / 糖果色 / 大地色 / 复古 / 粉彩",

  "focal_length": "焦距推测，如：24mm, 50mm, 85mm, 200mm, 广角, 长焦, 微距",
  "aperture": "光圈推测，如：f/1.4, f/2.8, f/4, f/8, f/16",
  "dof": "景深：极浅 / 浅景深 / 中景深 / 深景深 / 全景深",
  "bokeh": "焦外成像：无 / 轻微 / 明显 / 奶油散景 / 旋转焦外",

  "resolution": "画质分辨率：手机快拍 / 标准高清 / 专业级 / 电影级",
  "sharpness": "画面锐度：模糊 / 柔和 / 清晰 / 极锐利",
  "noise": "噪点程度：无 / 轻微 / 明显 / 严重",
  "artifacts": "画质瑕疵：无 / 压缩痕迹 / 过曝 / 欠曝 / 紫边 / 摩尔纹 / 噪点过多",

  "portrait_detail": {
    "gender": "男 / 女 / 无法判断",
    "age_group": "婴儿 / 儿童 / 少年 / 青年 / 中年 / 老年",
    "ethnicity_guess": "东亚 / 南亚 / 中东 / 非洲 / 欧洲 / 拉美 / 混血 / 无法判断",
    "skin_tone": "冷白 / 暖白 / 中性 / 小麦 / 古铜 / 深色",
    "face_visibility": "全脸清晰 / 侧脸 / 半遮 / 背影/无脸",
    "expression": "平静 / 微笑 / 大笑 / 悲伤 / 愤怒 / 惊讶 / 冷漠 / 妩媚 / 严肃 / 天真 / 魅惑 / 空洞 / 坚毅 / 慵懒 / 无法判断",
    "expression_intensity": 1,
    "eye_contact": "直视镜头 / 看别处 / 闭眼 / 无法判断",
    "face_shape": "瓜子脸 / 鹅蛋脸 / 圆脸 / 方脸 / 心形脸 / 长脸 / 菱形脸 / 无法判断",
    "eye_type": "单眼皮 / 双眼皮 / 内双 / 下垂眼 / 上挑眼 / 圆眼 / 细长眼 / 无法判断",
    "body_framing": "面部特写 / 头像 / 半身 / 七分身 / 全身 / 远景人像",
    "gaze_direction": "正中 / 左上 / 右上 / 左下 / 右下 / 上方 / 下方 / 无法判断",
    "pose": "静态站立 / 动态行走 / 奔跑 / 跳跃 / 坐姿 / 躺姿 / 跪姿 / 回眸 / 背影 / 战斗姿态 / 舞蹈 / 无法判断",
    "outfit_style": "自然语言描述穿搭风格，≤20字",
    "outfit_formality": "极休闲 / 休闲 / 商务休闲 / 正装 / 礼服 / 奇装异服",
    "makeup_visible": "无 / 淡妆 / 明显 / 浓妆 / 无法判断",
    "hair_color": "黑色 / 棕色 / 金色 / 红色 / 银色 / 粉色 / 蓝色 / ...",
    "hair_length": "短发 / 齐肩 / 长发 / 盘发 / 马尾 / 编发 / 光头",
    "hair_texture": "直发 / 微卷 / 卷发 / 波浪 / 爆炸",
    "bg_type": "纯色 / 模糊户外 / 模糊室内 / 清晰户外 / 清晰室内 / 影棚 / 无法判断",
    "lighting_type": "正面光 / 侧光 / 背光 / 逆光 / 顶光 / 漫反射 / 三点布光 / 自然光 / 霓虹光 / 烛光",
    "lighting_intensity": "极柔 / 柔和 / 正常 / 强烈 / 刺眼",
    "shot_type": "特写 / 近景 / 中景 / 全景 / 远景",
    "camera_angle": "仰视 / 平视 / 俯视 / 鸟瞰 / 荷兰角",
    "dof": "极浅 / 浅景深 / 中景深 / 深景深 / 全景深",
    "bokeh_quality": "无 / 轻微 / 明显 / 奶油散景"
  },

  "manga_detail": {
    "art_style": "日本漫画 / 美式漫画 / 欧洲漫画 / 韩式网漫 / 中式国漫 / 同人/插画 / 其他",
    "era": "70-80年代 / 90年代 / 2000年代 / 2010年代 / 2020年代 / 无法判断",
    "coloring": "全彩 / 黑白 / 灰度 / 双色调 / 局部上色 / 彩页(卷头)",
    "sub_style": "少年漫 / 少女漫 / 青年漫 / BL/GL / 萌系 / 机战 / 恐怖 / 日常 / 奇幻 / 科幻 / 运动 / 其他",
    "line_style": "细线 / 标准 / 粗线 / 毛笔感 / 铅笔感 / 钢笔感 / 无描边",
    "line_weight_variant": "均匀 / 粗细变化 / 极强变化",
    "character_count": 1,
    "character_type": ["人类", "兽人", "机器人"],
    "chibi_ratio": "无 / 部分 / 全部",
    "eye_style": "真实比例 / 略大 / 漫画大眼 / 豆豆眼 / 点眼",
    "nose_style": "写实 / 简笔 / 点 / 无 / 三角",
    "panel_layout": "无(单幅) / 2格 / 3-4格 / 多格 / 跨页",
    "composition_type": "角色主导 / 场景主导 / 均衡 / 抽象",
    "color_palette": ["颜色1", "颜色2"],
    "saturation_level": "极低 / 低 / 中 / 高 / 极高"
  },

  "commercial_detail": {
    "design_type": "产品摄影 / 电商白底图 / UI/UX界面 / 品牌Logo / 海报/banner / 包装设计 / 商业空间 / 菜单/画册 / 社交媒体素材 / 信息图表 / 其他",
    "industry": "时尚 / 美妆 / 3C电子 / 食品饮料 / 家居 / 汽车 / 医疗 / 教育 / 金融 / 旅游 / 游戏 / 体育 / 宠物 / 其他",
    "product_count": 1,
    "product_focus": "单品 / 组合 / 场景搭配 / 细节特写",
    "product_state": "全新 / 使用中 / 展示状态 / 无法判断",
    "bg_type": "纯白 / 纯色 / 摄影棚 / 场景实拍 / 3D渲染 / 渐变 / 透明底 / 纹理底",
    "text_role": "无 / 标题 / 说明 / 价格 / 标语 / 大段正文 / 水印",
    "color_scheme": "品牌色 / 极简黑白 / 高饱和撞色 / 莫兰迪 / 金属质感 / 霓虹 / 糖果色 / 大地色",
    "palette": ["颜色1", "颜色2"],
    "dominant_color": "string",
    "color_temp": "冷调 / 暖调 / 中性",
    "composition": "居中 / 三分法 / 对角线 / 对称 / 平铺 / 倾斜 / 负空间 / 黄金螺旋",
    "shot_distance": "微距特写 / 近景 / 中景 / 全景",
    "perspective": "正上方俯拍 / 45°角 / 正面平视 / 侧拍 / 仰拍",
    "resolution_quality": "手机快拍 / 标准商业 / 高端商业 / 电影级",
    "retouching_level": "无 / 基础调色 / 商业精修 / 过度修图",
    "lighting_setup": "自然光 / 单灯 / 双灯 / 三点布光 / 环形灯 / 扫描仪 / 无法判断"
  },

  "landscape_detail": {
    "scene_category": "纯自然 / 乡村田园 / 城市街景 / 城市天际线 / 室内空间 / 水下 / 天空/云海 / 太空/星际 / 废墟 / 幻想场景",
    "natural_element": "山 / 水(海/湖/河) / 森林 / 草原 / 沙漠 / 雪原 / 花田 / 峡谷 / 海滩 / 熔岩 / 无(纯城市)",
    "urban_element": "街道 / 广场 / 天际线 / 桥梁 / 轨道 / 霓虹招牌 / 集市 / 无(纯自然)",
    "time_of_day": "清晨 / 上午 / 正午 / 下午 / 黄昏 / 夜晚 / 午夜 / 蓝调时刻 / 无法判断",
    "season": "春 / 夏 / 秋 / 冬 / 无法判断",
    "weather": "晴 / 多云 / 阴 / 小雨 / 大雨 / 雪 / 雾 / 沙尘 / 雷暴 / 极光 / 无法判断",
    "atmosphere": "宁静 / 壮阔 / 神秘 / 忧郁 / 活力 / 肃穆 / 梦幻 / 恐怖 / 浪漫 / 赛博/科幻",
    "palette": ["颜色1", "颜色2", "颜色3"],
    "dominant_color": "string",
    "saturation": "极低 / 低 / 中 / 高 / 极高",
    "contrast": "极低 / 低 / 中 / 高 / 极高",
    "color_temp_guess": 5500,
    "aspect_ratio_guess": "1:1 / 3:2 / 4:3 / 16:9 / 21:9 / 9:16(竖) / 其他",
    "shot_type": "全景 / 远景 / 极远 / 广角 / 全景(panorama)",
    "horizon_position": "上1/3 / 中 / 下1/3 / 无明确地平线",
    "composition_rule": "三分法 / 对称 / 引导线 / 框架构图 / 黄金螺旋 / 居中 / 无明显规则",
    "leading_lines": true,
    "light_source": "太阳(可见) / 太阳(不可见/漫射) / 月亮 / 人造光(街灯/霓虹) / 无主导光源 / 多种混合",
    "light_direction": "顺光 / 侧光 / 逆光 / 顶光 / 漫反射 / 底光(罕见)",
    "shadows_length": "无 / 极短(正午) / 中等 / 很长(黄昏/清晨) / 人造",
    "volumetric_light": true,
    "reflection_visible": true,
    "is_hdr": true,
    "is_long_exposure": true,
    "drone_shot": true,
    "tilt_shift": true
  }
}

规则：
1. scenario + scenario_confidence 必填 — 先判断图片类型
2. 根据 scenario 填充对应的 *_detail 块（人像→portrait_detail, 漫画→manga_detail, 商业设计→commercial_detail, 风景→landscape_detail）
3. 所有顶层字段（styles/characters/expressions/clothing/props/poses/composition/scenes/lighting/face_shape/eye_type等）**全部必须填写**，不得留空
4. 颜色名用英文（如 red, blue, gold, black, white），其余文本用中文
5. 不适用或无法判断时填空字符串""或false/0，不要填null
6. color_palette: 列出图片中观察到的 3-5 个颜色名（英文）
7. portrait_detail.expression_intensity: 1-5 整数"""


# Default fallback values (used when config file not available)
DEFAULT_MODEL = "glm-4v-flash"
DEFAULT_BASE_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"


def _detect_config_path() -> str:
    """Resolve qwen_config.json relative to this file's location."""
    return os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "qwen_config.json")


def classify_genre(analysis: dict) -> str:
    """Classify image genre from AI analysis data.

    Priority: 1) AI's explicit scenario field, 2) keyword heuristics.
    Returns one of: anime, portrait, landscape, commercial, illustration, concept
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

    return "concept"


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
