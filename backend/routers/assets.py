"""Asset Library Router — extracted elements from images"""
import os, json, re
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from models import get_db, Asset, Tag


def _fix_encoding(text: str) -> str:
    """Fix GBK/Latin-1 garbled text caused by multipart form encoding issues."""
    if not text or not any(ord(c) > 127 for c in text):
        return text
    try:
        fixed = text.encode("latin-1").decode("gbk")
        cjk = sum(1 for c in fixed if "一" <= c <= "鿿")
        if cjk > sum(1 for c in text if "一" <= c <= "鿿"):
            return fixed
    except Exception:
        pass
    return text

router = APIRouter(prefix="/api/assets", tags=["assets"])

ASSETS_DIR = Path(__file__).resolve().parent.parent / "data" / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)


@router.get("")
def list_assets(tag: str = "", genre: str = "", page: int = 1, page_size: int = 50, db: Session = Depends(get_db)):
    q = db.query(Asset)
    if tag:
        q = q.filter(Asset.tags.any(Tag.name == tag))
    if genre:
        q = q.filter(Asset.genre == genre)
    total = q.count()
    rows = q.order_by(Asset.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    items = []
    for a in rows:
        item = {
            "id": a.id,
            "image_id": a.image_id,
            "name": a.name,
            "region_coords": a.region_coords,
            "thumbnail": a.thumbnail,
            "source_url": a.source_url,
            "analysis_text": a.analysis_text,
            "tags": [{"id": t.id, "name": t.name} for t in a.tags],
            "created_at": a.created_at,
            # v2.0 扩展字段
            "genre": a.genre or "",
            "storage_path": a.storage_path or "",
            "version_seq": a.version_seq,
            "version_num": a.version_num,
        }
        # 附加 parse_result 头部（不返回完整 JSON 以减少传输量）
        parse_result = a.get_parse_result()
        if parse_result:
            cls = parse_result.get("classification", {})
            item["scenario"] = cls.get("scenario", "")
            item["category"] = cls.get("category", "")
            item["scenario_confidence"] = cls.get("scenario_confidence", 0)
        else:
            item["scenario"] = ""
            item["category"] = ""
            item["scenario_confidence"] = 0
        items.append(item)
    return {"code": 200, "data": {"total": total, "page": page, "page_size": page_size, "items": items}}


@router.post("")
async def create_asset(
    name: str = Form(...),
    image_id: int = Form(...),
    region_coords: str = Form(""),
    analysis_text: str = Form(""),
    source_url: str = Form(""),
    file: UploadFile = File(None),
    tag_ids: str = Form("[]"),  # JSON array string
    db: Session = Depends(get_db),
):
    ts = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
    thumb_path = ""
    if file:
        ext = Path(file.filename).suffix.lower() or ".png"
        thumb_name = f"asset_{ts}{ext}"
        dest = ASSETS_DIR / thumb_name
        with open(dest, "wb") as buf:
            import shutil
            shutil.copyfileobj(file.file, buf)
        thumb_path = f"/old-assets/{thumb_name}"

    # Fix potential GBK encoding issue from multipart form
    name = _fix_encoding(name)
    analysis_text = _fix_encoding(analysis_text)

    asset = Asset(
        image_id=image_id,
        name=name,
        region_coords=region_coords,
        thumbnail=thumb_path,
        source_url=source_url,
        analysis_text=analysis_text,
        created_at=datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    db.add(asset)
    db.flush()

    tag_ids_list = json.loads(tag_ids) if isinstance(tag_ids, str) else tag_ids
    if tag_ids_list:
        tags = db.query(Tag).filter(Tag.id.in_(tag_ids_list)).all()
        asset.tags = tags

    db.commit()
    db.refresh(asset)
    return {"code": 200, "data": {
        "id": asset.id,
        "name": asset.name,
        "thumbnail": asset.thumbnail,
        "tags": [{"id": t.id, "name": t.name} for t in asset.tags],
    }}


from pydantic import BaseModel

class UpdateAnalysisBody(BaseModel):
    analysis: dict

CATEGORY_ORDER = [
    "styles", "characters", "expressions",
    "clothing", "details", "props",
    "poses", "composition", "scenes", "lighting",
]
CATEGORY_MULTI = {"clothing", "details", "composition"}

def _build_prompt_from_analysis(analysis_dict: dict) -> str:
    parts = []
    for cat in CATEGORY_ORDER:
        val = analysis_dict.get(cat, "")
        if isinstance(val, dict) and cat in CATEGORY_MULTI:
            for sub_val in val.values():
                if isinstance(sub_val, str) and sub_val.strip():
                    parts.append(sub_val.strip())
        elif isinstance(val, str) and val.strip():
            parts.append(val.strip())
    return ", ".join(parts)

@router.get("/{asset_id}")
def get_asset(asset_id: int, db: Session = Depends(get_db)):
    """Get full asset detail including parse_result."""
    a = db.query(Asset).filter(Asset.id == asset_id).first()
    if not a:
        raise HTTPException(404, "资产不存在")

    parse_result = a.get_parse_result()
    if parse_result:
        cls = parse_result.get("classification", {})
        scenario = cls.get("scenario", "")
        category = cls.get("category", "")
        scenario_confidence = cls.get("scenario_confidence", 0)
    else:
        scenario = ""
        category = ""
        scenario_confidence = 0
    return {
        "code": 200,
        "data": {
            "id": a.id,
            "image_id": a.image_id,
            "name": a.name,
            "region_coords": a.region_coords,
            "thumbnail": a.thumbnail,
            "source_url": a.source_url,
            "analysis_text": a.analysis_text,
            "parse_result": parse_result or {},
            "genre": a.genre or "",
            "storage_path": a.storage_path or "",
            "version_seq": a.version_seq,
            "version_num": a.version_num,
            "scenario": scenario,
            "category": category,
            "scenario_confidence": scenario_confidence,
            "tags": [{"id": t.id, "name": t.name} for t in a.tags],
            "created_at": a.created_at,
        }
    }


@router.put("/{asset_id}/analysis")
def update_analysis(asset_id: int, body: UpdateAnalysisBody, db: Session = Depends(get_db)):
    """Update an asset's analysis data (editable tags/categories)."""
    a = db.query(Asset).filter(Asset.id == asset_id).first()
    if not a:
        raise HTTPException(404, "资产不存在")

    analysis_data = body.analysis
    full_prompt = _build_prompt_from_analysis(analysis_data)

    a.region_coords = json.dumps(analysis_data, ensure_ascii=False)
    a.analysis_text = full_prompt
    db.commit()

    return {
        "code": 200,
        "data": {
            "analysis": analysis_data,
            "full_prompt": full_prompt,
        }
    }

@router.delete("/{asset_id}")
def delete_asset(asset_id: int, db: Session = Depends(get_db)):
    a = db.query(Asset).filter(Asset.id == asset_id).first()
    if not a:
        raise HTTPException(404, "资产不存在")
    if a.thumbnail:
        fp = Path(__file__).resolve().parent.parent / "data" / a.thumbnail.lstrip("/")
        if fp.exists():
            os.remove(fp)
    db.delete(a)
    db.commit()
    return {"code": 200, "data": None}
