"""Reference Image Router — manage reference links between assets."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from models import get_db, Asset, ReferenceLink

router = APIRouter(prefix="/api/references", tags=["references"])


@router.get("")
def list_references(genre: str = "", db: Session = Depends(get_db)):
    """List reference images (assets with genre=reference or source=external)."""
    query = db.query(Asset)
    if genre:
        query = query.filter(Asset.genre == genre)
    else:
        query = query.filter(Asset.genre == "reference")
    assets = query.order_by(Asset.id.desc()).all()
    items = []
    for a in assets:
        parse_result = a.get_parse_result() or {}
        items.append({
            "id": a.id,
            "name": a.name,
            "source_url": a.source_url,
            "genre": a.genre or "",
            "source_type": parse_result.get("parse_meta", {}).get("source", "unknown"),
            "created_at": a.created_at,
        })
    return {"code": 200, "data": items}


@router.get("/{asset_id}")
def get_asset_references(asset_id: int, db: Session = Depends(get_db)):
    """Get all reference links for a specific AI-generated asset."""
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(404, "资产不存在")

    links = db.query(ReferenceLink).filter(ReferenceLink.asset_id == asset_id).all()
    items = []
    for link in links:
        ref_asset = db.query(Asset).filter(Asset.id == link.ref_asset_id).first()
        items.append({
            "id": link.id,
            "ref_asset_id": link.ref_asset_id,
            "ref_type": link.ref_type or "",
            "description": link.description or "",
            "ref_name": ref_asset.name if ref_asset else "",
            "ref_url": ref_asset.source_url if ref_asset else "",
        })
    return {"code": 200, "data": items}


@router.post("/{asset_id}")
def add_reference(asset_id: int, ref_asset_id: int, ref_type: str = "style",
                  description: str = "", db: Session = Depends(get_db)):
    """Add a reference link from an AI asset to a reference image."""
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(404, "资产不存在")
    ref = db.query(Asset).filter(Asset.id == ref_asset_id).first()
    if not ref:
        raise HTTPException(404, "参考图不存在")

    link = ReferenceLink(
        asset_id=asset_id,
        ref_asset_id=ref_asset_id,
        ref_type=ref_type,
        description=description,
    )
    db.add(link)
    db.commit()
    db.refresh(link)

    # Also update parse_result.references
    parse_result = asset.get_parse_result() or {}
    refs = parse_result.get("references", [])
    refs.append({
        "ref_id": str(ref_asset_id),
        "ref_type": ref_type,
        "description": description,
    })
    parse_result["references"] = refs
    asset.set_parse_result(parse_result)
    db.commit()

    return {"code": 200, "data": {"id": link.id}}


@router.delete("/{asset_id}/{link_id}")
def remove_reference(asset_id: int, link_id: int, db: Session = Depends(get_db)):
    """Remove a reference link."""
    link = db.query(ReferenceLink).filter(
        ReferenceLink.id == link_id,
        ReferenceLink.asset_id == asset_id,
    ).first()
    if not link:
        raise HTTPException(404, "关联不存在")
    db.delete(link)
    db.commit()
    return {"code": 200, "data": None}
