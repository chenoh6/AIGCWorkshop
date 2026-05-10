"""Image Gallery Router — upload, analyze, list, delete"""
import os, json, shutil
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from models import get_db, ImageRecord, Asset, Tag
from schemas import ImageAnalysis
from core.versioning import allocate_sequence, get_next_version, build_storage_path, append_version_history

router = APIRouter(prefix="/api/gallery", tags=["gallery"])

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "data" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# v2.0 体裁目录根路径
STORAGE_ROOT = Path(__file__).resolve().parent.parent / "data" / "ai_assets"
STORAGE_ROOT.mkdir(parents=True, exist_ok=True)

# 确保体裁目录子树存在
_GENRE_TREE = {
    "anime": ["characters", "scenes", "expressions", "costumes", "action-poses", "multi-panel"],
    "portrait": ["headshot", "half-body", "full-body", "group", "boudoir"],
    "landscape": ["nature", "urban", "interior", "fantasy", "aerial"],
    "commercial": ["product", "poster", "ui-ux", "typography"],
    "illustration": ["concept-art", "character-design", "prop-design", "splash-art"],
    "reference": ["style", "composition", "lighting", "color", "character", "scene"],
    "unclassified": ["pending"],
}
for _genre, _subdirs in _GENRE_TREE.items():
    for _sub in _subdirs:
        (STORAGE_ROOT / _genre / _sub).mkdir(parents=True, exist_ok=True)
(STORAGE_ROOT / "_system").mkdir(parents=True, exist_ok=True)

ALLOWED_TYPES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}


def _save_json(name: str, data: dict):
    (DATA_DIR / name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def _load_json(name: str) -> dict:
    p = DATA_DIR / name
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


CATEGORY_ORDER = [
    "styles", "characters", "expressions",
    "clothing", "details", "props",
    "poses", "composition", "scenes", "lighting",
]
CATEGORY_MULTI = {"clothing", "details", "composition"}


def _build_prompt_from_analysis(analysis_dict: dict) -> str:
    """Build a full prompt string from 10-category analysis data."""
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


_PLACEHOLDER_VALUES = {"无法判断", "不能判断", "不确定", "未知", "无", "不适用", "其他", "无明确规则", "无主导光源", "", "无文字"}


def _is_valid_name(val: str) -> bool:
    """Check if a value is meaningful (not a placeholder or too short)."""
    return bool(val and val.strip() and val.strip() not in _PLACEHOLDER_VALUES and len(val.strip()) >= 2)


def _build_asset_name(analysis: dict) -> str:
    """Generate a concise human-readable asset name from analysis data."""
    style = analysis.get("styles", "").split(",")[0].strip() if analysis.get("styles") else ""
    if not _is_valid_name(style):
        style = ""
    clothing = ""
    clothing_data = analysis.get("clothing", {})
    if isinstance(clothing_data, dict):
        for pref in ["tops", "dress", "outerwear"]:
            val = clothing_data.get(pref, "")
            if val:
                clothing = val.split(",")[0].strip()
                if _is_valid_name(clothing):
                    break
                clothing = ""
    character = analysis.get("characters", "").split(",")[0].strip() if analysis.get("characters") else ""
    if not _is_valid_name(character):
        character = ""
    pose = analysis.get("poses", "").split(",")[0].strip() if analysis.get("poses") else ""
    if not _is_valid_name(pose):
        pose = ""
    parts = [p for p in [style, clothing, character, pose] if p]
    return " + ".join(parts) if parts else "unnamed"


def _infer_subdir(genre: str, analysis: dict) -> str:
    """Infer storage subdirectory from genre and analysis data."""
    if genre == "anime":
        panel_count = analysis.get("panel_count", 1) or 1
        if panel_count > 1:
            return "multi-panel"
        pd = analysis.get("portrait_detail", {}) or {}
        if pd.get("body_framing") in ("头像", "面部特写"):
            return "characters"
        if pd.get("art_style") and pd.get("coloring"):
            return "characters"
        return "characters"
    if genre == "portrait":
        pd = analysis.get("portrait_detail", {}) or {}
        bf = pd.get("body_framing", "")
        if "特写" in bf or "头像" in bf or "面部" in bf:
            return "headshot"
        if "半身" in bf or "七分" in bf:
            return "half-body"
        if "全身" in bf or "远景" in bf:
            return "full-body"
        return "half-body"
    if genre == "landscape":
        ld = analysis.get("landscape_detail", {}) or {}
        cat = ld.get("scene_category", "")
        if any(k in cat for k in ["城市", "街道", "天际线", "霓虹"]):
            return "urban"
        if any(k in cat for k in ["室内", "水下"]):
            return "interior"
        if any(k in cat for k in ["幻想", "赛博"]):
            return "fantasy"
        return "nature"
    if genre == "commercial":
        cd = analysis.get("commercial_detail", {}) or {}
        dt = cd.get("design_type", "")
        if "UI" in dt or "界面" in dt:
            return "ui-ux"
        if "海报" in dt or "banner" in dt:
            return "poster"
        if "产品" in dt or "白底" in dt:
            return "product"
        if "文字" in dt or "排版" in dt:
            return "typography"
        return "poster"
    if genre == "illustration":
        return "concept-art"
    if genre == "unclassified":
        return "pending"
    return ""


def _collect_tag_names(analysis: dict, genre: str = "") -> set:
    """Extract tag name strings from analysis data — 10-dim + facial + color + lens + quality."""
    seen = set()
    skip_vals = {"无法判断", "无", "不适用", "true", "false", "",
                 "不能判断", "不确定", "未知", "无明确规则", "其他", "无主导光源"}

    def _add(name: str):
        if not name or len(name.strip()) < 2:
            return
        key = name.strip().lower()
        if key in seen or key in skip_vals:
            return
        seen.add(key)

    def _add_text(text: str):
        """Split comma-separated text and add each token as tag."""
        if not text or not text.strip():
            return
        for w in text.replace(",", " ").split():
            w = w.strip().strip(".,;:!?\"'")
            if len(w) >= 2 and w.lower() not in skip_vals:
                _add(w)

    def _add_dict_values(d: dict):
        """Add all string values from a dict (skip bools/ints)."""
        if not isinstance(d, dict):
            return
        for _fk, fv in d.items():
            if isinstance(fv, bool):
                continue
            if isinstance(fv, (int, float)) and not isinstance(fv, bool):
                continue
            if isinstance(fv, str) and fv.strip():
                _add(fv.strip())

    # 1. Genre as built-in tag
    genre_labels = {"anime": "动漫", "portrait": "人像", "landscape": "风景",
                    "commercial": "商业设计", "illustration": "插画", "concept": "概念",
                    "unclassified": "未分类"}
    if genre and genre in genre_labels:
        _add(genre_labels[genre])

    # 2. Top-level text fields (10-dim)
    for cat in ("styles", "characters", "expressions", "props", "poses", "scenes", "lighting"):
        _add_text(analysis.get(cat, ""))

    # 3. Dict-type fields: clothing, details, composition
    for cat in ("clothing", "details", "composition"):
        _add_dict_values(analysis.get(cat, {}))

    # 4. Color palette
    palette = analysis.get("color_palette", [])
    if isinstance(palette, list):
        for c in palette:
            if isinstance(c, str) and c.strip():
                _add(c.strip())

    # 5. Facial feature fields (new)
    for ff in ("face_shape", "eye_type", "nose_type", "lip_type", "eyebrow_type"):
        _add_text(analysis.get(ff, ""))

    # 6. Style meta fields (new)
    for sf in ("primary_style", "rendering"):
        _add_text(analysis.get(sf, ""))
    secondary = analysis.get("secondary_styles", [])
    if isinstance(secondary, list):
        for s in secondary:
            if isinstance(s, str) and s.strip():
                _add(s.strip())
    elif isinstance(secondary, str) and secondary.strip():
        _add_text(secondary)

    # 7. Color meta fields (new)
    for cf in ("dominant_color", "color_temp", "saturation", "contrast", "color_scheme"):
        _add_text(analysis.get(cf, ""))

    # 8. Lens fields (new)
    for lf in ("focal_length", "aperture", "dof", "bokeh"):
        _add_text(analysis.get(lf, ""))

    # 9. Quality fields (new)
    for qf in ("resolution", "sharpness", "noise", "artifacts"):
        _add_text(analysis.get(qf, ""))

    # 10. Detail blocks — extract meaningful string fields
    for detail_key in ("portrait_detail", "manga_detail", "landscape_detail", "commercial_detail"):
        detail = analysis.get(detail_key, {}) or {}
        _add_dict_values(detail)

    return seen


@router.post("/upload")
async def upload_images(files: list[UploadFile] = File(...), db: Session = Depends(get_db)):
    """Upload image files, save to disk, return file infos for analysis."""
    saved = []
    for f in files:
        ext = Path(f.filename).suffix.lower()
        if ext not in ALLOWED_TYPES:
            continue
        ts = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
        new_name = f"{ts}_{f.filename}"
        dest = UPLOAD_DIR / new_name
        with open(dest, "wb") as buf:
            shutil.copyfileobj(f.file, buf)

        # Save a DB record initially without analysis
        record = ImageRecord(
            filename=new_name,
            original_name=f.filename,
            analysis="{}",
            full_prompt="",
            image_url=f"/uploads/{new_name}",
            created_at=datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        saved.append({
            "id": record.id,
            "filename": new_name,
            "original_name": f.filename,
            "image_url": record.image_url,
            "created_at": record.created_at,
        })
    return {"code": 200, "data": saved}


@router.put("/{record_id}/analyze")
def save_analysis(record_id: int, body: ImageAnalysis, db: Session = Depends(get_db)):
    """Save human analysis result for an image record."""
    record = db.query(ImageRecord).filter(ImageRecord.id == record_id).first()
    if not record:
        raise HTTPException(404, "记录不存在")

    analysis_dict = body.model_dump()
    record.analysis = json.dumps(analysis_dict, ensure_ascii=False)
    record.full_prompt = _build_prompt_from_analysis(analysis_dict)
    db.commit()
    return {"code": 200, "data": {"id": record.id, "full_prompt": record.full_prompt}}


@router.get("/ai-key")
def get_ai_key():
    """Get the saved AI API key (masked)."""
    config = _load_json("qwen_config.json")
    key = config.get("api_key", "")
    masked = key[:8] + "****" + key[-4:] if len(key) > 12 else ""
    return {"code": 200, "data": {"key": key, "key_masked": masked, "has_key": bool(key)}}


@router.post("/ai-key")
def set_ai_key(key: str = Form(...)):
    """Save AI API key permanently."""
    _save_json("qwen_config.json", {"api_key": key, "model": "qwen-image-2.0-pro"})
    return {"code": 200, "data": {"saved": True}}


@router.post("/{record_id}/analyze-with-ai")
def analyze_with_ai(record_id: int, db: Session = Depends(get_db)):
    """Use Vision API to analyze an image (unified prompt — all scenarios)."""
    from core.qwen_analyze import analyze_image as ai_analyze

    config = _load_json("qwen_config.json")
    api_key = config.get("api_key", "")
    if not api_key:
        raise HTTPException(400, "请先配置 AI API key")

    record = db.query(ImageRecord).filter(ImageRecord.id == record_id).first()
    if not record:
        raise HTTPException(404, "记录不存在")

    image_path = str(UPLOAD_DIR / record.filename)
    if not os.path.exists(image_path):
        raise HTTPException(404, "图片文件不存在")

    result = ai_analyze(
        image_path, api_key,
        base_url=config.get("base_url", ""),
        model=config.get("vision_model") or config.get("model", ""),
    )

    if not result.get("success"):
        raise HTTPException(502, result.get("error", "分析失败"))

    analysis_data = result["analysis"]
    full_prompt = _build_prompt_from_analysis(analysis_data)

    # ── v2.0: Genre classification ──
    from core.qwen_analyze import classify_genre, categorize_scenario, _build_parse_result, _build_subject
    genre = classify_genre(analysis_data)
    scenario = categorize_scenario(genre, analysis_data)
    parse_result = _build_parse_result(
        analysis_data, genre, scenario,
        parse_model=config.get("vision_model") or config.get("model", "") or result.get("model", ""),
    )

    # ── v2.0: Storage path with versioning ──
    subject = _build_subject(analysis_data)

    # Infer subdir from genre + analysis data
    subdir = _infer_subdir(genre, analysis_data)

    seq = allocate_sequence(genre, subdir, subject, db) if genre else 1
    ver = get_next_version(genre, subdir, subject, seq, db) if genre else 1
    file_ext = Path(record.filename).suffix.lstrip(".") if record.filename else "png"
    storage_path = build_storage_path(genre, subdir, subject, seq, ver, file_ext) if genre else ""

    # ── v2.0: Copy file to genre-based storage ──
    if storage_path:
        dst_dir = STORAGE_ROOT / Path(storage_path).parent
        dst_dir.mkdir(parents=True, exist_ok=True)
        src_file = UPLOAD_DIR / record.filename
        if src_file.exists():
            import shutil as _shutil
            _shutil.copy2(str(src_file), str(STORAGE_ROOT / storage_path))

    # ── Auto-create Asset ──
    asset_name = _build_asset_name(analysis_data)
    source_url = record.image_url or ""
    asset = Asset(
        image_id=record.id,
        name=asset_name,
        source_url=source_url,
        analysis_text=full_prompt,
        region_coords=json.dumps(analysis_data, ensure_ascii=False),
        created_at=datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        # v2.0 新字段
        parse_result=json.dumps(parse_result, ensure_ascii=False),
        genre=genre,
        storage_path=storage_path if storage_path else None,
        version_seq=seq,
        version_num=ver,
    )
    db.add(asset)
    db.flush()

    # ── Auto-generate tags from analysis ──
    tag_names = _collect_tag_names(analysis_data, genre=genre)
    # Ensure all tag names exist in DB
    for tag_name in tag_names:
        existing = db.query(Tag).filter(Tag.name == tag_name).first()
        if not existing:
            db.add(Tag(name=tag_name))
    db.flush()
    # Re-query all tags as fresh ORM objects
    auto_tags = db.query(Tag).filter(Tag.name.in_(tag_names)).all() if tag_names else []
    # Merge with image's existing tags (deduped)
    image_tags = list(record.tags) if record.tags else []
    seen_ids = set()
    merged = []
    for t in image_tags + auto_tags:
        if t.id not in seen_ids:
            seen_ids.add(t.id)
            merged.append(t)
    asset.tags = merged
    db.flush()

    # ── Remove ImageRecord (keep file on disk for asset source_url) ──
    record.tags = []  # detach tag associations
    db.flush()
    db.delete(record)
    db.commit()

    return {
        "code": 200,
        "data": {
            "analysis": analysis_data,
            "full_prompt": full_prompt,
            "parse_result": parse_result,
            "genre": genre,
            "storage_path": storage_path,
            "asset": {
                "id": asset.id,
                "name": asset.name,
                "source_url": asset.source_url,
                "analysis_text": asset.analysis_text,
                "region_coords": asset.region_coords,
                "genre": asset.genre,
                "storage_path": asset.storage_path,
                "version_seq": asset.version_seq,
                "version_num": asset.version_num,
                "tags": [{"id": t.id, "name": t.name} for t in asset.tags],
            },
        }
    }


@router.get("")
def list_images(page: int = 1, page_size: int = 50, db: Session = Depends(get_db)):
    """List all image records."""
    total = db.query(ImageRecord).count()
    rows = db.query(ImageRecord).order_by(ImageRecord.id.desc()).offset((page-1)*page_size).limit(page_size).all()
    items = []
    for r in rows:
        try:
            analysis = json.loads(r.analysis) if r.analysis else {}
        except (json.JSONDecodeError, TypeError):
            analysis = {}
        items.append({
            "id": r.id,
            "filename": r.filename,
            "original_name": r.original_name or r.filename,
            "analysis": analysis,
            "analysis_mode": r.analysis_mode or "portrait",
            "full_prompt": r.full_prompt or "",
            "image_url": r.image_url or "",
            "tags": [{"id": t.id, "name": t.name} for t in r.tags],
            "created_at": r.created_at,
        })
    return {"code": 200, "data": {"total": total, "page": page, "page_size": page_size, "items": items}}


@router.get("/{record_id}")
def get_image(record_id: int, db: Session = Depends(get_db)):
    """Get a single image record."""
    r = db.query(ImageRecord).filter(ImageRecord.id == record_id).first()
    if not r:
        raise HTTPException(404, "记录不存在")
    try:
        analysis = json.loads(r.analysis) if r.analysis else {}
    except (json.JSONDecodeError, TypeError):
        analysis = {}
    return {"code": 200, "data": {
        "id": r.id, "filename": r.filename,
        "original_name": r.original_name or r.filename,
        "analysis": analysis, "analysis_mode": r.analysis_mode or "portrait",
        "full_prompt": r.full_prompt or "",
        "image_url": r.image_url or "",
        "tags": [{"id": t.id, "name": t.name} for t in r.tags],
        "created_at": r.created_at,
    }}


@router.delete("/{record_id}")
def delete_image(record_id: int, db: Session = Depends(get_db)):
    """Delete image record and file."""
    r = db.query(ImageRecord).filter(ImageRecord.id == record_id).first()
    if not r:
        raise HTTPException(404, "记录不存在")
    # Delete file from disk
    file_path = UPLOAD_DIR / r.filename
    if file_path.exists():
        os.remove(file_path)
    db.delete(r)
    db.commit()
    return {"code": 200, "data": None}
