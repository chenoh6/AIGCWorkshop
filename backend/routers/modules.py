"""Prompt Modules CRUD + Tags API"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
import json
from datetime import datetime

from models import get_db, PromptModule
from schemas import ModuleCreate, ModuleUpdate
from core.merge import aggregate_tags

router = APIRouter(prefix="/api/modules", tags=["modules"])


@router.get("/tags/all")
def get_all_tags(db: Session = Depends(get_db)):
    return {"code": 200, "data": aggregate_tags(db)}


@router.get("")
def list_modules(
    category: Optional[str] = Query(None),
    subcategory: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    tag: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(PromptModule)
    if category:
        q = q.filter(PromptModule.category == category)
    if subcategory:
        q = q.filter(PromptModule.subcategory == subcategory)
    if search:
        q = q.filter(PromptModule.content.contains(search))
    if tag:
        q = q.filter(PromptModule.tags.contains(tag))

    total = q.count()
    rows = q.order_by(PromptModule.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for r in rows:
        try:
            tags = json.loads(r.tags)
        except (json.JSONDecodeError, TypeError):
            tags = []
        items.append({
            "id": r.id, "name": r.name, "category": r.category,
            "subcategory": r.subcategory, "content": r.content,
            "tags": tags, "weight": r.weight,
            "source_char": r.source_char, "image_url": r.image_url,
            "created_at": r.created_at, "updated_at": r.updated_at,
        })

    return {"code": 200, "data": {"total": total, "page": page, "page_size": page_size, "items": items}}


@router.get("/{module_id}")
def get_module(module_id: int, db: Session = Depends(get_db)):
    m = db.query(PromptModule).filter(PromptModule.id == module_id).first()
    if not m:
        raise HTTPException(404, "模块不存在")
    try:
        tags = json.loads(m.tags)
    except (json.JSONDecodeError, TypeError):
        tags = []
    return {"code": 200, "data": {
        "id": m.id, "name": m.name, "category": m.category,
        "subcategory": m.subcategory, "content": m.content,
        "tags": tags, "weight": m.weight,
        "source_char": m.source_char, "image_url": m.image_url,
        "created_at": m.created_at, "updated_at": m.updated_at,
    }}


@router.post("")
def create_module(body: ModuleCreate, db: Session = Depends(get_db)):
    now = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    m = PromptModule(
        name=body.name, category=body.category, subcategory=body.subcategory,
        content=body.content, tags=json.dumps(body.tags, ensure_ascii=False),
        weight=body.weight, source_char=body.source_char,
        image_url=body.image_url, created_at=now, updated_at=now,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    try:
        tags = json.loads(m.tags)
    except (json.JSONDecodeError, TypeError):
        tags = []
    return {"code": 200, "data": {
        "id": m.id, "name": m.name, "category": m.category,
        "subcategory": m.subcategory, "content": m.content,
        "tags": tags, "weight": m.weight,
        "source_char": m.source_char, "image_url": m.image_url,
        "created_at": m.created_at, "updated_at": m.updated_at,
    }}


@router.put("/{module_id}")
def update_module(module_id: int, body: ModuleUpdate, db: Session = Depends(get_db)):
    m = db.query(PromptModule).filter(PromptModule.id == module_id).first()
    if not m:
        raise HTTPException(404, "模块不存在")
    now = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    if body.name is not None: m.name = body.name
    if body.category is not None: m.category = body.category
    if body.subcategory is not None: m.subcategory = body.subcategory
    if body.content is not None: m.content = body.content
    if body.tags is not None: m.tags = json.dumps(body.tags, ensure_ascii=False)
    if body.weight is not None: m.weight = body.weight
    if body.source_char is not None: m.source_char = body.source_char
    if body.image_url is not None: m.image_url = body.image_url
    m.updated_at = now
    db.commit()
    db.refresh(m)
    try:
        tags = json.loads(m.tags)
    except (json.JSONDecodeError, TypeError):
        tags = []
    return {"code": 200, "data": {
        "id": m.id, "name": m.name, "category": m.category,
        "subcategory": m.subcategory, "content": m.content,
        "tags": tags, "weight": m.weight,
        "source_char": m.source_char, "image_url": m.image_url,
        "created_at": m.created_at, "updated_at": m.updated_at,
    }}


@router.delete("/{module_id}")
def delete_module(module_id: int, db: Session = Depends(get_db)):
    m = db.query(PromptModule).filter(PromptModule.id == module_id).first()
    if not m:
        raise HTTPException(404, "模块不存在")
    db.delete(m)
    db.commit()
    return {"code": 200, "data": None}
