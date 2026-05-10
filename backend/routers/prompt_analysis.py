"""Prompt 智能分析：粘贴原始 prompt → AI 拆分为 10 类 → 存入模块+模板"""
import json, os, requests, re
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from models import get_db, PromptModule, PromptTemplate
from core.merge import CATEGORY_ORDER, CATEGORY_MULTI, DEFAULT_NEGATIVE

router = APIRouter(prefix="/api/prompt", tags=["prompt"])

QWEN_CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "qwen_config.json"
)

# ── 启发式关键词（降级用） ──
HEURISTIC_RULES: list[tuple[re.Pattern, str, Optional[str]]] = [
    # characters
    (re.compile(r"\b(1girl|1boy|2girls|2boys|solo|young|teen|adult|"
                r"fair skin|dark skin|pale skin|delicate|"
                r"medium breasts|large breasts|small breasts)\b", re.I), "characters", None),
    # expressions
    (re.compile(r"\b(smile|frown|stare|glare|expression|"
                r"cold|aloof|distant|detached|sad|angry|happy|"
                r"gentle|serious|playful)\b", re.I), "expressions", None),
    # styles
    (re.compile(r"\b(photorealistic|anime|painting|illustration|"
                r"cinematic|sketch|watercolor|oil painting|"
                r"concept art|digital art|realistic|"
                r"aesthetic|style|artwork)\b", re.I), "styles", None),
    # clothing - tops
    (re.compile(r"\b(qipao|blouse|shirt|jacket|vest|"
                r"off.shoulder|crop top|top|bra)\b", re.I), "clothing", "tops"),
    # clothing - bottoms
    (re.compile(r"\b(skirt|pants|shorts|wide.leg|"
                r"mini skirt|tight skirt|slit)\b", re.I), "clothing", "bottoms"),
    # clothing - shoes
    (re.compile(r"\b(stilettos|heels|boots|sandals|shoes|flats|"
                r"pumps|high heel)\b", re.I), "clothing", "shoes"),
    # clothing - hosiery
    (re.compile(r"\b(stockings|pantyhose|fishnet|"
                r"knee.highs|socks|hosiery|stocking)\b", re.I), "clothing", "hosiery"),
    # clothing - bare
    (re.compile(r"\b(barefoot|bare legs|exposed|bare)\b", re.I), "clothing", "bare"),
    # clothing - accessories
    (re.compile(r"\b(earrings|hairpin|choker|bracelet|necklace|"
                r"ring|accessor|jewelry|hair ornament)\b", re.I), "clothing", "accessories"),
    # details - hair
    (re.compile(r"\b(hair|braid|ponytail|bangs|"
                r"flowing hair|wet hair|messy bun|"
                r"backlit hair|flyaway|luminous hair)\b", re.I), "details", "hair"),
    # details - skin
    (re.compile(r"\b(glossy skin|dewy|water droplet|"
                r"skin reflection|moist|sheen|luminous skin|"
                r"skin texture|pores|goosebumps)\b", re.I), "details", "skin"),
    # details - tattoo
    (re.compile(r"\b(tattoo|ink|tribal|body art|"
                r"linework|sleeve)\b", re.I), "details", "tattoo"),
    # details - body
    (re.compile(r"\b(collarbone|veins|freckles|moles|"
                r"slender fingers|navel|ribs|"
                r"visible|body features)\b", re.I), "details", "body"),
    # props
    (re.compile(r"\b(holding|fan|sword|weapon|umbrella|"
                r"cup|flower|mirror|phone|camera|"
                r"book|lantern|wine glass|glass)\b", re.I), "props", None),
    # poses
    (re.compile(r"\b(kneeling|standing|sitting|lying|"
                r"pose|posing|stretching|bending|"
                r"on back|on side|crouching|"
                r"looking back|turned|leaning)\b", re.I), "poses", None),
    # composition - angle
    (re.compile(r"\b(overhead|bird.s eye|worm.s eye|"
                r"low angle|high angle|top down|"
                r"from above|from below|front view|side view)\b", re.I), "composition", "angle"),
    # composition - framing
    (re.compile(r"\b(mirror|reflection|frame|silhouette|"
                r"doorway|window frame|framed|"
                r"through window|through door|"
                r"upper body|half body|full body|tight framing)\b", re.I), "composition", "framing"),
    # composition - lens
    (re.compile(r"\b(mm|wide angle|macro|"
                r"shallow depth|tilt.shift|"
                r"fisheye|telephoto|lens)\b", re.I), "composition", "lens"),
    # scenes
    (re.compile(r"\b(mansion|building|room|indoor|outdoor|"
                r"street|alley|forest|beach|garden|"
                r"castle|temple|interior|exterior|"
                r"bamboo|concrete|staircase|corridor|"
                r"background|behind|environment|"
                r"confined|cardboard box|submerged|"
                r"narrow corridor|cramped|wrapped)\b", re.I), "scenes", None),
    # lighting
    (re.compile(r"\b(lighting|backlight|flash|golden hour|"
                r"sunlight|moonlight|ambient|"
                r"vignette|shadow|glow|rim light|"
                r"bright|dim|dark|muted|colorful|"
                r"neon|warm|cool|harsh|soft)\b", re.I), "lighting", None),
]

ANALYSIS_SYSTEM_PROMPT = """You are a prompt analysis assistant for Stable Diffusion. Split the given prompt into 10 categories.

Return ONLY a valid JSON object (no markdown, no explanation):

{
  "styles": "",
  "characters": "",
  "expressions": "",
  "clothing": {"tops": "", "bottoms": "", "shoes": "", "hosiery": "", "bare": "", "accessories": ""},
  "details": {"skin": "", "tattoo": "", "hair": "", "body": ""},
  "props": "",
  "poses": "",
  "composition": {"angle": "", "framing": "", "lens": ""},
  "scenes": "",
  "lighting": ""
}

Rules:
- Keep original wording, only split.
- clothing subcategories: tops, bottoms, shoes, hosiery, bare, accessories
- details subcategories: skin, tattoo, hair, body
- composition subcategories: angle, framing, lens
- Use empty string "" when nothing matches.
- Do NOT write the literal text "text or empty string" in any value."""


class AnalyzeRequest(BaseModel):
    text: str
    negative: Optional[str] = None
    save: bool = False
    template_name: Optional[str] = None


# ── 工具函数 ──

def _load_qwen_cfg() -> dict:
    if os.path.exists(QWEN_CONFIG_PATH):
        with open(QWEN_CONFIG_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {}


def _call_llm(prompt_text: str) -> dict | None:
    cfg = _load_qwen_cfg()
    api_key = cfg.get("api_key")
    if not api_key:
        return None
    model = cfg.get("model", "qwen-turbo")
    base_url = cfg.get("base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions")

    try:
        resp = requests.post(
            base_url,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": ANALYSIS_SYSTEM_PROMPT},
                    {"role": "user", "content": f"Analyze this prompt:\n\n{prompt_text}"},
                ],
                "temperature": 0.05,
                "max_tokens": 2000,
            },
            timeout=60,
        )
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"[prompt_analysis] LLM call failed: {e}")
        return None

    content = content.strip()
    if content.startswith("```"):
        for fence in ("```json\n", "```json", "```"):
            if content.startswith(fence):
                content = content[len(fence):]
        if content.endswith("```"):
            content = content[:-3]
    content = content.strip()
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        print(f"[prompt_analysis] JSON parse failed: {e}")
        return None


def _classify_heuristic(text: str) -> dict:
    """降级方案：用关键词匹配把 prompt 片段分到 10 类。"""
    # 按逗号拆成片段
    fragments = [f.strip() for f in text.replace("\n", ",").split(",") if f.strip()]

    result = {
        "styles": [], "characters": [], "expressions": [],
        "clothing": {"tops": [], "bottoms": [], "shoes": [], "hosiery": [], "bare": [], "accessories": []},
        "details": {"skin": [], "tattoo": [], "hair": [], "body": []},
        "props": [], "poses": [],
        "composition": {"angle": [], "framing": [], "lens": []},
        "scenes": [], "lighting": [],
    }

    def _add(cat, subcat, frag):
        if subcat:
            if isinstance(result[cat], dict) and subcat in result[cat]:
                result[cat][subcat].append(frag)
        else:
            result[cat].append(frag)

    for frag in fragments:
        matched = False
        for pattern, cat, subcat in HEURISTIC_RULES:
            if pattern.search(frag):
                _add(cat, subcat, frag)
                matched = True
                break
        if not matched:
            # 未匹配的默认放到 characters 或 scenes
            result["scenes"].append(frag)

    # 把列表合并成字符串
    def _finalize(val):
        if isinstance(val, list):
            return ", ".join(val) if val else ""
        if isinstance(val, dict):
            return {k: ", ".join(v) if v else "" for k, v in val.items()}
        return str(val)

    return {k: _finalize(v) for k, v in result.items()}


def _extract_tags(text: str, max_tags: int = 5) -> list[str]:
    words = [w.strip().strip(",") for w in text.split() if w.strip()]
    seen = set()
    tags = []
    for w in words:
        wc = w.strip(".,;:!?")
        if len(wc) > 2 and wc not in seen:
            seen.add(wc)
            tags.append(wc)
    return tags[:max_tags]


def _normalize_newlines(obj):
    if isinstance(obj, str):
        s = obj.replace("\n", ", ").replace("\r", "")
        # Clean up literal placeholder text from LLM
        s = s.replace("text or empty string", "").replace("\"\"", "")
        return s.strip().strip(",").strip()
    if isinstance(obj, dict):
        return {k: _normalize_newlines(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_normalize_newlines(i) for i in obj]
    return obj


# ── 分类优先级去重规则 ──
# 这些词一旦出现在 details/body 中，就禁止出现在其他分类
_BODY_FEATURE_TERMS = [
    "锁骨", "collarbone",
    "肩颈线条", "肩颈", "颈部线条", "颈部",
    "下颌线", "jawline",
    "下颌", "喉结",
    "血管", "veins",
    "雀斑", "freckles",
    "痣", "moles", "mole",
    "筋骨", "肋骨", "ribs",
    "指节", "关节", "膝盖",
    "脚踝", "脚背", "脚趾",
]

# 分类优先级（数字越小优先级越高）
_CATEGORY_PRIORITY = {
    "details": 0,
    "clothing": 1,
    "characters": 2,
    "expressions": 3,
    "props": 4,
    "poses": 5,
    "composition": 6,
    "styles": 7,
    "scenes": 8,
    "lighting": 9,
}


def _dedup_modules(modules: list[dict]) -> list[dict]:
    """去重 + 按优先级规则清理跨分类冲突。"""
    # 1) 精确内容去重（同分类同内容只留一条）
    seen: set[tuple[str, str]] = set()
    unique = []
    for m in modules:
        key = (m["category"], m["content"])
        if key not in seen:
            seen.add(key)
            unique.append(m)

    # 2) 跨分类冲突：如果一条内容包含 body_feature 词且出现在多个分类，
    #    只保留优先级最高的那条
    content_groups: dict[str, list[dict]] = {}
    for m in unique:
        content_groups.setdefault(m["content"], []).append(m)

    result = []
    for content, group in content_groups.items():
        if len(group) == 1:
            result.append(group[0])
            continue

        # 检查是否包含 body feature 词
        has_body_feature = any(t in content for t in _BODY_FEATURE_TERMS)

        if has_body_feature:
            # 保留 details 中的那条（如果有），否则保留优先级最高的
            detail_item = next((m for m in group if m["category"] == "details"), None)
            if detail_item:
                result.append(detail_item)
                continue

        # 默认策略：保留优先级最高的分类
        group.sort(key=lambda m: _CATEGORY_PRIORITY.get(m["category"], 99))
        result.append(group[0])

    return result


def _analysis_to_module_list(analysis: dict) -> list[dict]:
    modules = []
    for cat in ["styles", "characters", "expressions", "props", "poses", "scenes", "lighting"]:
        val = analysis.get(cat, "")
        if isinstance(val, str) and val.strip():
            modules.append({"category": cat, "content": val.strip()})
    for cat in ["clothing", "details", "composition"]:
        subs = analysis.get(cat, {})
        if isinstance(subs, dict):
            for subcat, val in subs.items():
                if isinstance(val, str) and val.strip():
                    modules.append({"category": cat, "subcategory": subcat, "content": val.strip()})
        elif isinstance(subs, str) and subs.strip():
            modules.append({"category": cat, "content": subs.strip()})
    return _dedup_modules(modules)


def _save_modules(modules: list[dict], db: Session) -> list[int]:
    now = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    ids = []
    for m in modules:
        exist = db.query(PromptModule).filter(
            PromptModule.category == m["category"],
            PromptModule.content == m["content"],
        ).first()
        if exist:
            ids.append(exist.id)
            continue
        name = m["content"][:50].strip(",").strip() or f"auto-{m['category']}"
        pm = PromptModule(
            name=name,
            category=m["category"],
            subcategory=m.get("subcategory"),
            content=m["content"],
            tags=json.dumps(_extract_tags(m["content"]), ensure_ascii=False),
            weight=1.0,
            created_at=now,
            updated_at=now,
        )
        db.add(pm)
        db.flush()
        ids.append(pm.id)
    db.commit()
    return ids


def _build_full_prompt(modules: list[dict]) -> str:
    grouped = {}
    for m in modules:
        grouped.setdefault(m["category"], []).append(m)
    ordered = []
    for cat in CATEGORY_ORDER:
        ordered.extend(grouped.get(cat, []))
    return ", ".join(m["content"] for m in ordered)


# ── 批量导入 ──

class BatchItem(BaseModel):
    text: str
    name: Optional[str] = None

class BatchImportRequest(BaseModel):
    items: list[BatchItem]
    format: str = "auto"  # "auto" | "json" | "text"
    skip_duplicates: bool = True


@router.post("/batch-import")
def batch_import(body: BatchImportRequest, db: Session = Depends(get_db)):
    """批量导入：每项用 AI 分类后存入 prompt_modules。"""
    now = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    total = len(body.items)
    imported = 0
    skipped = 0
    results = []

    for i, item in enumerate(body.items):
        text = item.text.strip()
        if not text:
            skipped += 1
            continue

        # 尝试 AI / 降级分类
        raw = _call_llm(text)
        if raw:
            raw = _normalize_newlines(raw)
            module_list = _analysis_to_module_list(raw)
        else:
            heuristic = _classify_heuristic(text)
            module_list = _analysis_to_module_list(heuristic)

        if not module_list:
            # 整段作为一个 scenes 模块
            module_list = [{"category": "scenes", "content": text}]

        saved_ids = []
        for m in module_list:
            if body.skip_duplicates:
                exist = db.query(PromptModule).filter(
                    PromptModule.category == m["category"],
                    PromptModule.content == m["content"],
                ).first()
                if exist:
                    saved_ids.append(exist.id)
                    continue

            name = item.name or m["content"][:50].strip(",").strip() or f"batch-{i}-{m['category']}"
            pm = PromptModule(
                name=name,
                category=m["category"],
                subcategory=m.get("subcategory"),
                content=m["content"],
                tags=json.dumps(_extract_tags(m["content"]), ensure_ascii=False),
                weight=1.0,
                created_at=now,
                updated_at=now,
            )
            db.add(pm)
            db.flush()
            saved_ids.append(pm.id)
            imported += 1

        results.append({
            "index": i,
            "input": text[:80],
            "modules_count": len(module_list),
            "module_ids": saved_ids,
            "llm_used": raw is not None,
        })

    db.commit()
    return {
        "code": 200,
        "data": {
            "total": total,
            "imported": imported,
            "skipped": skipped,
            "results": results,
        },
    }


# ── 单条 API ──

@router.post("/analyze")
def analyze_prompt(body: AnalyzeRequest, db: Session = Depends(get_db)):
    text = body.text.strip()
    if not text:
        raise HTTPException(400, "prompt text is empty")

    # 1) 尝试 LLM
    raw = _call_llm(text)
    llm_ok = raw is not None

    if llm_ok:
        raw = _normalize_newlines(raw)
        module_list = _analysis_to_module_list(raw)
    else:
        # 2) 降级：启发式分类
        heuristic = _classify_heuristic(text)
        module_list = _analysis_to_module_list(heuristic)

    full_prompt = _build_full_prompt(module_list)

    saved = {"template": None, "module_ids": [], "modules_created": 0}
    module_ids = []
    if body.save:
        module_ids = _save_modules(module_list, db)
        name = body.template_name or f"AI导入-{datetime.utcnow().strftime('%m%d%H%M')}"
        negative = body.negative or DEFAULT_NEGATIVE
        tpl = PromptTemplate(
            name=name,
            modules=json.dumps(module_list, ensure_ascii=False),
            positive=full_prompt,
            negative=negative,
            module_ids=json.dumps(module_ids),
            created_at=datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        db.add(tpl)
        db.commit()
        db.refresh(tpl)
        saved["template"] = {"id": tpl.id, "name": tpl.name, "positive": tpl.positive}
        saved["module_ids"] = module_ids
        saved["modules_created"] = len(module_list)

    return {
        "code": 200,
        "data": {
            "llm_used": llm_ok,
            "analysis": raw if llm_ok else heuristic,
            "modules": module_list,
            "full_prompt": full_prompt,
            "negative": body.negative or DEFAULT_NEGATIVE,
            "order": CATEGORY_ORDER,
            "saved": saved,
        },
    }
