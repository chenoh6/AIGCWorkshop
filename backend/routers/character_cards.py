"""Character Cards Router — extract character data from assets, CRUD"""
import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from models import get_db, Asset, CharacterCard

router = APIRouter(prefix="/api/character-cards", tags=["character-cards"])


def _extract_features(parse_result: dict) -> str:
    """Build features_text from asset parse_result."""
    parts = []
    chars = (parse_result.get("characters") or "").strip()
    if chars:
        parts.append(chars)
    expr = (parse_result.get("expressions") or "").strip()
    if expr:
        parts.append(expr)
    clothing = parse_result.get("clothing", {}) or {}
    cloth_parts = []
    for v in clothing.values():
        if isinstance(v, str) and v.strip():
            cloth_parts.append(v.strip())
    if cloth_parts:
        parts.append("，".join(cloth_parts))
    poses = (parse_result.get("poses") or "").strip()
    if poses:
        parts.append(poses)
    return "；".join(parts)


def _extract_gen_prompt(parse_result: dict, asset: Asset) -> str:
    """Get gen prompt from parse_result or fallback to analysis_text."""
    prompt_block = parse_result.get("prompt", {}) or {}
    pos = (prompt_block.get("positive") or "").strip()
    if pos:
        return pos
    if asset.analysis_text:
        return asset.analysis_text
    return ""


@router.get("")
def list_cards(page: int = 1, page_size: int = 20, search: str = "",
               db: Session = Depends(get_db)):
    """List all character cards with pagination."""
    q = db.query(CharacterCard)
    if search:
        q = q.filter(CharacterCard.name.like(f"%{search}%"))
    total = q.count()
    rows = q.order_by(CharacterCard.id.desc()).offset(
        (page - 1) * page_size).limit(page_size).all()
    items = []
    for c in rows:
        items.append({
            "id": c.id,
            "asset_id": c.asset_id,
            "name": c.name,
            "image_url": c.image_url or "",
            "features_text": c.features_text or "",
            "gen_prompt": c.gen_prompt or "",
            "tags": c.get_tags(),
            "created_at": c.created_at,
        })
    return {
        "code": 200,
        "data": {"total": total, "page": page, "page_size": page_size, "items": items},
    }


@router.get("/{card_id}")
def get_card(card_id: int, db: Session = Depends(get_db)):
    """Get a single character card detail."""
    c = db.query(CharacterCard).filter(CharacterCard.id == card_id).first()
    if not c:
        raise HTTPException(404, "人物卡不存在")
    return {
        "code": 200,
        "data": {
            "id": c.id,
            "asset_id": c.asset_id,
            "name": c.name,
            "image_url": c.image_url or "",
            "features_text": c.features_text or "",
            "gen_prompt": c.gen_prompt or "",
            "tags": c.get_tags(),
            "created_at": c.created_at,
        },
    }


@router.post("/extract/{asset_id}")
def extract_character_card(asset_id: int, db: Session = Depends(get_db)):
    """Extract character data from an asset and create a CharacterCard.

    Dedup: if a card already exists for this asset_id, return it.
    """
    # Check existing
    existing = db.query(CharacterCard).filter(
        CharacterCard.asset_id == asset_id).first()
    if existing:
        return {
            "code": 200,
            "data": {
                "id": existing.id,
                "asset_id": existing.asset_id,
                "name": existing.name,
                "image_url": existing.image_url or "",
                "features_text": existing.features_text or "",
                "gen_prompt": existing.gen_prompt or "",
                "tags": existing.get_tags(),
                "created_at": existing.created_at,
                "existing": True,
            },
        }

    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(404, "资产不存在")

    parse_result = asset.get_parse_result() or {}

    features_text = _extract_features(parse_result)
    gen_prompt = _extract_gen_prompt(parse_result, asset)
    name = asset.name or features_text[:30] or "未命名人物"
    image_url = asset.source_url or ""
    tag_names = [t.name for t in asset.tags] if asset.tags else []

    card = CharacterCard(
        asset_id=asset.id,
        name=name,
        image_url=image_url,
        features_text=features_text,
        gen_prompt=gen_prompt,
        tags=json.dumps(tag_names, ensure_ascii=False),
        created_at=datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    db.add(card)
    db.commit()
    db.refresh(card)

    return {
        "code": 200,
        "data": {
            "id": card.id,
            "asset_id": card.asset_id,
            "name": card.name,
            "image_url": card.image_url or "",
            "features_text": card.features_text or "",
            "gen_prompt": card.gen_prompt or "",
            "tags": card.get_tags(),
            "created_at": card.created_at,
            "existing": False,
        },
    }


@router.delete("/{card_id}")
def delete_card(card_id: int, db: Session = Depends(get_db)):
    """Delete a character card."""
    c = db.query(CharacterCard).filter(CharacterCard.id == card_id).first()
    if not c:
        raise HTTPException(404, "人物卡不存在")
    db.delete(c)
    db.commit()
    return {"code": 200, "data": None}
