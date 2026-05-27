"""Вспомогательные функции для пропусков и списка КПП."""
import re

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Pass, SecurityObject
from app.services.checkpoints import is_checkpoint

_PASS_NUM_RE = re.compile(r"^([A-Z]+)-(\d+)$")


def checkpoint_ids_for_pass(p: Pass) -> list[int]:
    if p.checkpoint_ids:
        return list(dict.fromkeys(p.checkpoint_ids))
    return [p.checkpoint_id]


def pass_allows_checkpoint(p: Pass, checkpoint_id: int) -> bool:
    return checkpoint_id in checkpoint_ids_for_pass(p)


def validate_checkpoint_ids(db: Session, checkpoint_ids: list[int]) -> list[int]:
    unique = list(dict.fromkeys(checkpoint_ids))
    if not unique:
        raise HTTPException(status_code=422, detail="Выберите хотя бы один КПП")

    for cid in unique:
        obj = db.get(SecurityObject, cid)
        if obj is None or not is_checkpoint(obj):
            raise HTTPException(
                status_code=400,
                detail=f"Объект с ID {cid} не является действующим КПП",
            )
    return unique


def _max_suffix_for_prefix(db: Session, prefix: str, default_start: int) -> int:
    rows = (
        db.query(Pass.pass_number)
        .filter(Pass.pass_number.like(f"{prefix}-%"))
        .all()
    )
    max_num = default_start
    for (num,) in rows:
        m = _PASS_NUM_RE.match(num.strip().upper())
        if m and m.group(1) == prefix:
            max_num = max(max_num, int(m.group(2)))
    return max_num


def suggest_pass_numbers(
    db: Session,
    *,
    count: int = 8,
    pass_type: str = "постоянный",
) -> list[str]:
    """Свободные номера пропусков для выбора при выдаче."""
    if pass_type == "временный":
        prefixes = [("V", 200000)]
    else:
        prefixes = [("P", 100000)]

    suggestions: list[str] = []
    for prefix, start in prefixes:
        next_num = _max_suffix_for_prefix(db, prefix, start) + 1
        attempts = 0
        while len(suggestions) < count and attempts < count * 3:
            candidate = f"{prefix}-{next_num}"
            if not db.query(Pass).filter(Pass.pass_number == candidate).first():
                suggestions.append(candidate)
            next_num += 1
            attempts += 1
    return suggestions


def pass_allowed_at_checkpoint(p: Pass, checkpoint_id: int) -> bool:
    return checkpoint_id in checkpoint_ids_for_pass(p)


def checkpoint_names_for_pass(db: Session, p: Pass) -> list[str]:
    ids = checkpoint_ids_for_pass(p)
    if not ids:
        return []
    rows = db.query(SecurityObject).filter(SecurityObject.id.in_(ids)).all()
    by_id = {r.id: r.name for r in rows}
    return [by_id[i] for i in ids if i in by_id]
