"""Workbench: tag-based prompt merging"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from models import get_db
from schemas import MergeRequest
from core.merge import merge_by_tags

router = APIRouter(prefix="/api/workbench", tags=["workbench"])


@router.post("/merge")
def merge(body: MergeRequest, db: Session = Depends(get_db)):
    selections = [{"tag": s.tag, "category": s.category, "subcategory": s.subcategory}
                   for s in body.tag_selections]
    result = merge_by_tags(selections, db)
    return {"code": 200, "data": result}
