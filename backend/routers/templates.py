"""Templates CRUD"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
import json
from datetime import datetime

from models import get_db, PromptTemplate
from schemas import TemplateCreate

router = APIRouter(prefix="/api/templates", tags=["templates"])


@router.get("")
def list_templates(
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=50),
    db: Session = Depends(get_db),
):
    q = db.query(PromptTemplate)
    if search:
        q = q.filter(PromptTemplate.name.contains(search) | PromptTemplate.positive.contains(search))
    total = q.count()
    rows = q.order_by(PromptTemplate.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    items = []
    for r in rows:
        try:
            mods = json.loads(r.modules)
        except (json.JSONDecodeError, TypeError):
            mods = []
        try:
            mids = json.loads(r.module_ids) if r.module_ids else None
        except (json.JSONDecodeError, TypeError):
            mids = None
        items.append({
            "id": r.id, "name": r.name, "preview_url": r.preview_url,
            "modules": mods, "positive": r.positive, "negative": r.negative,
            "module_ids": mids, "created_at": r.created_at,
        })
    return {"code": 200, "data": {"total": total, "page": page, "page_size": page_size, "items": items}}


@router.get("/{template_id}")
def get_template(template_id: int, db: Session = Depends(get_db)):
    r = db.query(PromptTemplate).filter(PromptTemplate.id == template_id).first()
    if not r:
        raise HTTPException(404, "模板不存在")
    try:
        mods = json.loads(r.modules)
    except (json.JSONDecodeError, TypeError):
        mods = []
    try:
        mids = json.loads(r.module_ids) if r.module_ids else None
    except (json.JSONDecodeError, TypeError):
        mids = None
    return {"code": 200, "data": {
        "id": r.id, "name": r.name, "preview_url": r.preview_url,
        "modules": mods, "positive": r.positive, "negative": r.negative,
        "module_ids": mids, "created_at": r.created_at,
    }}


@router.post("")
def create_template(body: TemplateCreate, db: Session = Depends(get_db)):
    now = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    t = PromptTemplate(
        name=body.name, preview_url=body.preview_url,
        modules=json.dumps(body.modules, ensure_ascii=False),
        positive=body.positive, negative=body.negative,
        module_ids=json.dumps(body.module_ids) if body.module_ids else None,
        created_at=now,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    try:
        mods = json.loads(t.modules)
    except (json.JSONDecodeError, TypeError):
        mods = []
    return {"code": 200, "data": {
        "id": t.id, "name": t.name, "preview_url": t.preview_url,
        "modules": mods, "positive": t.positive, "negative": t.negative,
        "created_at": t.created_at,
    }}


@router.delete("/{template_id}")
def delete_template(template_id: int, db: Session = Depends(get_db)):
    r = db.query(PromptTemplate).filter(PromptTemplate.id == template_id).first()
    if not r:
        raise HTTPException(404, "模板不存在")
    db.delete(r)
    db.commit()
    return {"code": 200, "data": None}
