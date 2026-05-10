"""Import modules from filesystem (materials/ JSON)"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import json, os
from datetime import datetime

from models import get_db, PromptModule

router = APIRouter(prefix="/api/import", tags=["import"])

MATERIALS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "..", "data", "materials")

CATEGORY_MAP = {
    "styles": "styles", "风格": "styles",
    "characters": "characters", "人物": "characters",
    "expressions": "expressions", "表情": "expressions",
    "clothing": "clothing", "穿搭": "clothing",
    "details": "details", "细节": "details",
    "props": "props", "道具": "props",
    "poses": "poses", "姿势": "poses",
    "composition": "composition", "构图": "composition",
    "scenes": "scenes", "场景": "scenes",
    "lighting": "lighting", "光影": "lighting",
}


@router.post("/from-filesystem")
def import_from_filesystem(db: Session = Depends(get_db)):
    imported = 0
    skipped = 0

    if not os.path.isdir(MATERIALS_DIR):
        return {"code": 200, "data": {"imported": 0, "skipped": 0, "message": f"目录不存在: {MATERIALS_DIR}"}}

    for fname in os.listdir(MATERIALS_DIR):
        if not fname.endswith(".json"):
            continue
        path = os.path.join(MATERIALS_DIR, fname)
        with open(path, "r", encoding="utf-8") as f:
            try:
                records = json.load(f)
            except json.JSONDecodeError:
                skipped += 1
                continue

        if not isinstance(records, list):
            records = [records]

        now = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        for rec in records:
            name = rec.get("name", os.path.splitext(fname)[0])
            raw_cat = rec.get("category", "")
            category = CATEGORY_MAP.get(raw_cat, raw_cat)
            subcategory = rec.get("subcategory") or None
            content = rec.get("content", "").strip()
            if not content:
                skipped += 1
                continue

            tags = rec.get("tags", [])
            if isinstance(tags, str):
                tags = [t.strip() for t in tags.split(",") if t.strip()]

            # 检查重复
            existing = db.query(PromptModule).filter(
                PromptModule.category == category,
                PromptModule.content == content
            ).first()
            if existing:
                skipped += 1
                continue

            m = PromptModule(
                name=name, category=category, subcategory=subcategory,
                content=content, tags=json.dumps(tags, ensure_ascii=False),
                weight=rec.get("weight", 1.0),
                source_char=rec.get("source_char") or None,
                image_url=rec.get("image_url") or None,
                created_at=now, updated_at=now,
            )
            db.add(m)
            imported += 1

    db.commit()
    return {"code": 200, "data": {"imported": imported, "skipped": skipped, "message": f"导入 {imported} 条，跳过 {skipped} 条"}}
