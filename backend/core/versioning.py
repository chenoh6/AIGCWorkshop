"""Version management — sequence allocation, version increment, history tracking."""
from sqlalchemy.orm import Session
from models import Asset


def allocate_sequence(genre: str, subdir: str, subject: str, db: Session) -> int:
    """Allocate next sequence number for genre+subdir+subject combination.

    Queries the maximum existing sequence for matching assets and returns +1.
    Falls back to 1 for brand-new subjects.
    """
    pattern = f"%/{genre}_{subdir}_{subject}_%"
    max_seq = (
        db.query(Asset.version_seq)
        .filter(
            Asset.genre == genre,
            Asset.storage_path.like(pattern),
            Asset.version_seq.isnot(None),
        )
        .order_by(Asset.version_seq.desc())
        .first()
    )
    if max_seq and max_seq[0]:
        return max_seq[0] + 1
    return 1


def get_next_version(genre: str, subdir: str, subject: str, seq: int, db: Session) -> int:
    """Get the next version number for a specific sequence.

    If the sequence exists, increment its max version by 1.
    Otherwise return 1 (new sequence).
    """
    max_ver = (
        db.query(Asset.version_num)
        .filter(
            Asset.genre == genre,
            Asset.storage_path.like(f"%/{genre}_{subdir}_{subject}_{seq:03d}_%"),
        )
        .order_by(Asset.version_num.desc())
        .first()
    )
    if max_ver and max_ver[0]:
        return max_ver[0] + 1
    return 1


def build_storage_path(genre: str, subdir: str, subject: str, seq: int, version: int, ext: str = "png") -> str:
    """Build the full storage path relative to storage root.

    Format: {genre}/{subdir}/{genre}_{subdir}_{subject}_{seq:03d}_v{version}.{ext}
    """
    filename = f"{genre}_{subdir}_{subject}_{seq:03d}_v{version}.{ext}"
    return f"{genre}/{subdir}/{filename}"


def append_version_history(asset: Asset, change_type: str, seed: int | None = None, diff: str = "") -> list[dict]:
    """Append a version history entry to the asset's parse_result."""
    from datetime import datetime

    parse_result = asset.get_parse_result() or {}
    history = parse_result.get("version_history", [])

    entry = {
        "version": f"v{asset.version_num or 1}",
        "date": datetime.utcnow().strftime("%Y-%m-%d"),
        "change_type": change_type,
        "seed": seed,
        "diff": diff,
    }
    history.append(entry)
    parse_result["version_history"] = history
    asset.set_parse_result(parse_result)
    return history
