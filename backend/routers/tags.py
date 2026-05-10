"""Tag Management Router — create, list, delete tags; attach to images/assets"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel

from models import get_db, Tag, ImageRecord, Asset, image_tags, asset_tags

router = APIRouter(prefix="/api/tags", tags=["tags"])


# --- Tag CRUD ---

@router.get("")
def list_tags(db: Session = Depends(get_db)):
    """List tags sorted by usage frequency descending (most-used first)."""
    tags = (
        db.query(Tag, func.count(asset_tags.c.asset_id).label("usage"))
        .outerjoin(asset_tags, Tag.id == asset_tags.c.tag_id)
        .group_by(Tag.id)
        .order_by(func.count(asset_tags.c.asset_id).desc(), Tag.id)
        .all()
    )
    return {
        "code": 200,
        "data": [
            {"id": t.Tag.id, "name": t.Tag.name, "usage_count": t.usage}
            for t in tags
        ],
    }


class TagCreate(BaseModel):
    name: str


@router.post("")
def create_tag(body: TagCreate, db: Session = Depends(get_db)):
    existing = db.query(Tag).filter(Tag.name == body.name).first()
    if existing:
        return {"code": 200, "data": {"id": existing.id, "name": existing.name}}
    tag = Tag(name=body.name)
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return {"code": 200, "data": {"id": tag.id, "name": tag.name}}


@router.delete("/{tag_id}")
def delete_tag(tag_id: int, db: Session = Depends(get_db)):
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        raise HTTPException(404, "标签不存在")
    db.execute(image_tags.delete().where(image_tags.c.tag_id == tag_id))
    db.execute(asset_tags.delete().where(asset_tags.c.tag_id == tag_id))
    db.delete(tag)
    db.commit()
    return {"code": 200, "data": None}


# --- Image Tagging ---

@router.get("/images/{image_id}")
def get_image_tags(image_id: int, db: Session = Depends(get_db)):
    img = db.query(ImageRecord).filter(ImageRecord.id == image_id).first()
    if not img:
        raise HTTPException(404, "图片不存在")
    return {"code": 200, "data": [{"id": t.id, "name": t.name} for t in img.tags]}


class ImageTagBody(BaseModel):
    tag_ids: list[int]


@router.post("/images/{image_id}")
def set_image_tags(image_id: int, body: ImageTagBody, db: Session = Depends(get_db)):
    img = db.query(ImageRecord).filter(ImageRecord.id == image_id).first()
    if not img:
        raise HTTPException(404, "图片不存在")
    tags = db.query(Tag).filter(Tag.id.in_(body.tag_ids)).all()
    img.tags = tags
    db.commit()
    return {"code": 200, "data": [{"id": t.id, "name": t.name} for t in tags]}


# --- Asset Tagging ---

class AssetTagBody(BaseModel):
    tag_ids: list[int]


@router.post("/assets/{asset_id}")
def set_asset_tags(asset_id: int, body: AssetTagBody, db: Session = Depends(get_db)):
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(404, "资产不存在")
    tags = db.query(Tag).filter(Tag.id.in_(body.tag_ids)).all()
    asset.tags = tags
    db.commit()
    return {"code": 200, "data": [{"id": t.id, "name": t.name} for t in tags]}
