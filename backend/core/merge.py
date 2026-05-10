"""合并引擎 — 10 面板体系"""
import json
from datetime import datetime

CATEGORY_ORDER = [
    "styles", "characters", "expressions",
    "clothing", "details", "props",
    "poses", "composition", "scenes", "lighting"
]

CATEGORY_MULTI = {"clothing", "details", "composition"}

DEFAULT_NEGATIVE = (
    "worst quality, low quality, blurry, ugly, deformed, bad anatomy, "
    "extra limbs, mutated hands, bad hands, watermark, text, signature"
)

def merge_modules(modules: list[dict]) -> dict:
    """modules: [{id, category, content, subcategory?}, ...]"""
    grouped = {}
    for m in modules:
        cat = m["category"]
        if cat not in grouped:
            grouped[cat] = []
        if not any(x["content"] == m["content"] for x in grouped[cat]):
            grouped[cat].append(m)

    ordered = []
    for cat in CATEGORY_ORDER:
        if cat in grouped:
            ordered.extend(grouped[cat])

    full_prompt = ", ".join(m["content"] for m in ordered)

    snapshot = []
    for m in ordered:
        s = {"id": m.get("id"), "category": m["category"], "content": m["content"]}
        if m.get("subcategory"):
            s["subcategory"] = m["subcategory"]
        snapshot.append(s)

    return {
        "positive": snapshot,
        "full_prompt": full_prompt,
        "negative": DEFAULT_NEGATIVE,
        "order": CATEGORY_ORDER,
    }


def merge_by_tags(tag_selections: list[dict], db) -> dict:
    from models import PromptModule

    selected = []
    for sel in tag_selections:
        cat = sel["category"]
        tag_q = sel["tag"].strip()
        subcat = sel.get("subcategory")

        q = db.query(PromptModule).filter(PromptModule.category == cat)
        if subcat:
            q = q.filter(PromptModule.subcategory == subcat)

        candidates = q.all()
        matched = None
        for m in candidates:
            if not m.tags:
                continue
            try:
                tags_list = json.loads(m.tags)
            except json.JSONDecodeError:
                continue
            if tag_q in tags_list:
                matched = m
                break

        if matched:
            selected.append({
                "id": matched.id,
                "category": matched.category,
                "subcategory": matched.subcategory,
                "content": matched.content,
            })

    return merge_modules(selected)


def aggregate_tags(db) -> list[dict]:
    from models import PromptModule
    rows = db.query(PromptModule.id, PromptModule.category,
                     PromptModule.subcategory, PromptModule.tags).all()

    tag_map = {}
    for _, cat, subcat, tags_json in rows:
        if not tags_json:
            continue
        try:
            tags = json.loads(tags_json)
        except json.JSONDecodeError:
            continue
        for tag in tags:
            tag = tag.strip()
            if not tag:
                continue
            if tag not in tag_map:
                tag_map[tag] = []
            ctx = {"category": cat, "subcategory": subcat}
            if ctx not in tag_map[tag]:
                tag_map[tag].append(ctx)

    return [{"name": t, "contexts": ctx} for t, ctx in sorted(tag_map.items())]
