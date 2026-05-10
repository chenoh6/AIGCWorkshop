"""Image Generator Router — compose prompts from assets/character cards"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from models import get_db, Asset, CharacterCard

router = APIRouter(prefix="/api/generator", tags=["generator"])


class ComposeRequest(BaseModel):
    mode: str        # "群像" | "人像创作" | "场景创作"
    asset_ids: list[int]
    style: str = ""
    pose: str = ""
    composition: str = ""


@router.post("/compose")
def compose_prompt(body: ComposeRequest, db: Session = Depends(get_db)):
    """Assemble a composite prompt from selected assets/cards by mode."""
    if body.mode == "群像":
        cards = db.query(CharacterCard).filter(
            CharacterCard.id.in_(body.asset_ids[:3])).all()
        if not cards:
            raise HTTPException(400, "请至少选择一张人物卡")
        prompts = []
        for c in cards:
            p = c.gen_prompt or c.features_text or c.name or ""
            if p:
                prompts.append(p)
        prefix = "三个人共同出镜"
        if body.composition:
            prefix += f"，{body.composition}"
        assembled = prefix + "，" + "，".join(prompts)

    elif body.mode == "人像创作":
        if not body.asset_ids:
            raise HTTPException(400, "请选择一张人物卡")
        card = db.query(CharacterCard).filter(
            CharacterCard.id == body.asset_ids[0]).first()
        if not card:
            raise HTTPException(404, "人物卡不存在")
        parts = []
        base = card.gen_prompt or card.features_text or card.name or ""
        if base:
            parts.append(base)
        if body.style:
            parts.append(body.style)
        if body.pose:
            parts.append(body.pose)
        if body.composition:
            parts.append(body.composition)
        assembled = "，".join(parts)

    elif body.mode == "场景创作":
        assets = db.query(Asset).filter(Asset.id.in_(body.asset_ids)).all()
        if not assets:
            raise HTTPException(400, "请至少选择一个场景资产")
        descriptions = []
        for a in assets:
            pr = a.get_parse_result() or {}
            desc = (pr.get("scenes") or "").strip() or a.analysis_text or ""
            if desc:
                descriptions.append(desc)
        if body.composition:
            descriptions.append(body.composition)
        assembled = "，".join(descriptions) if descriptions else ""

    else:
        raise HTTPException(400, f"未知模式: {body.mode}")

    return {
        "code": 200,
        "data": {
            "prompt": assembled,
            "mode": body.mode,
        },
    }
