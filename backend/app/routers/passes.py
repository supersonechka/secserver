import logging
import math

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import assert_admin_password, get_current_user, require_roles
from app.models import Pass, SecurityObject, User
from app.schemas import (
    AdminDeleteRequest,
    PaginatedPasses,
    PassBlockRequest,
    PassCreate,
    PassNumberSuggestions,
    PassOut,
    PassUnblockRequest,
    PassUpdate,
)
from app.security import ilike_contains, validate_search_query
from app.services.checkpoints import is_checkpoint
from app.services.passes import (
    checkpoint_ids_for_pass,
    checkpoint_names_for_pass,
    suggest_pass_numbers,
    validate_checkpoint_ids,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/passes", tags=["passes-rgr"])


def _to_out(p: Pass, db: Session) -> PassOut:
    ids = checkpoint_ids_for_pass(p)
    names = checkpoint_names_for_pass(db, p)
    return PassOut(
        id=p.id,
        pass_number=p.pass_number,
        holder_name=p.holder_name,
        holder_type=p.holder_type,
        pass_type=p.pass_type,
        valid_from=p.valid_from,
        valid_until=p.valid_until,
        checkpoint_id=ids[0] if ids else p.checkpoint_id,
        checkpoint_ids=ids,
        status=p.status,
        block_reason=p.block_reason,
        issued_by_id=p.issued_by_id,
        created_at=p.created_at,
        checkpoint_name=", ".join(names) if names else (p.checkpoint.name if p.checkpoint else None),
        checkpoint_names=names,
    )


@router.get("/suggest-numbers", response_model=PassNumberSuggestions)
def suggest_numbers(
    pass_type: str = Query("постоянный"),
    count: int = Query(8, ge=1, le=20),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin", "operator")),
):
    if pass_type not in ("постоянный", "временный"):
        raise HTTPException(status_code=422, detail="pass_type: постоянный или временный")
    numbers = suggest_pass_numbers(db, count=count, pass_type=pass_type)
    return PassNumberSuggestions(suggestions=numbers, default=numbers[0] if numbers else None)


@router.get("/checkpoints", response_model=list)
def list_checkpoints(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    objects = db.query(SecurityObject).order_by(SecurityObject.name).all()
    return [
        {"id": o.id, "name": o.name, "location": o.location, "type": o.type}
        for o in objects
        if is_checkpoint(o)
    ]


@router.get("", response_model=PaginatedPasses)
def list_passes(
    page: int = Query(1, ge=1),
    limit: int = Query(12, ge=1, le=100),
    status_filter: str | None = Query(None, alias="status"),
    pass_type: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(Pass).options(joinedload(Pass.checkpoint))
    if status_filter:
        query = query.filter(Pass.status == status_filter)
    if pass_type:
        query = query.filter(Pass.pass_type == pass_type)
    if search:
        validate_search_query(search)
        query = query.filter(
            ilike_contains(Pass.holder_name, search)
            | ilike_contains(Pass.pass_number, search)
        )
    query = query.order_by(Pass.id.desc())
    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()
    pages = max(1, math.ceil(total / limit)) if total else 1
    return PaginatedPasses(
        items=[_to_out(p, db) for p in items],
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )


@router.get("/{pass_id}", response_model=PassOut)
def get_pass(
    pass_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    p = (
        db.query(Pass)
        .options(joinedload(Pass.checkpoint))
        .filter(Pass.id == pass_id)
        .first()
    )
    if p is None:
        raise HTTPException(status_code=404, detail="Пропуск не найден")
    return _to_out(p, db)


@router.post("", response_model=PassOut, status_code=status.HTTP_201_CREATED)
def create_pass(
    body: PassCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "operator")),
):
    checkpoint_ids = validate_checkpoint_ids(db, body.checkpoint_ids)

    number = body.pass_number.strip().upper()
    if db.query(Pass).filter(Pass.pass_number == number).first():
        raise HTTPException(status_code=409, detail="Номер пропуска уже существует")

    if body.pass_type == "временный" and body.valid_until is None:
        raise HTTPException(
            status_code=422, detail="Для временного пропуска укажите valid_until"
        )

    p = Pass(
        pass_number=number,
        holder_name=body.holder_name,
        holder_type=body.holder_type,
        pass_type=body.pass_type,
        valid_from=body.valid_from,
        valid_until=body.valid_until,
        checkpoint_id=checkpoint_ids[0],
        checkpoint_ids=checkpoint_ids,
        issued_by_id=user.id,
        status="активен",
    )
    db.add(p)
    db.commit()
    p = (
        db.query(Pass)
        .options(joinedload(Pass.checkpoint))
        .filter(Pass.id == p.id)
        .first()
    )
    logger.info(
        "Pass %s issued by %s for checkpoints %s",
        number,
        user.username,
        checkpoint_ids,
    )
    return _to_out(p, db)


@router.put("/{pass_id}", response_model=PassOut)
def update_pass(
    pass_id: int,
    body: PassUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin")),
):
    p = db.get(Pass, pass_id)
    if p is None:
        raise HTTPException(status_code=404, detail="Пропуск не найден")

    data = body.model_dump(exclude_unset=True)
    if "checkpoint_ids" in data:
        ids = validate_checkpoint_ids(db, data.pop("checkpoint_ids"))
        p.checkpoint_ids = ids
        p.checkpoint_id = ids[0]

    new_type = data.get("pass_type", p.pass_type)
    new_until = data.get("valid_until", p.valid_until)
    if new_type == "временный" and new_until is None:
        raise HTTPException(
            status_code=422, detail="Для временного пропуска укажите valid_until"
        )
    if new_type == "постоянный":
        data.setdefault("valid_until", None)

    if data.get("status") == "активен":
        data.setdefault("block_reason", "")

    for key, value in data.items():
        setattr(p, key, value)

    db.commit()
    p = (
        db.query(Pass)
        .options(joinedload(Pass.checkpoint))
        .filter(Pass.id == pass_id)
        .first()
    )
    logger.info("Pass %s updated by %s", p.pass_number, user.username)
    return _to_out(p, db)


@router.post("/{pass_id}/block", response_model=PassOut)
def block_pass(
    pass_id: int,
    body: PassBlockRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin")),
):
    p = db.get(Pass, pass_id)
    if p is None:
        raise HTTPException(status_code=404, detail="Пропуск не найден")
    assert_admin_password(db, body.admin_password)
    p.status = "заблокирован"
    p.block_reason = body.reason
    db.commit()
    p = (
        db.query(Pass)
        .options(joinedload(Pass.checkpoint))
        .filter(Pass.id == pass_id)
        .first()
    )
    logger.info("Pass %s blocked by %s", p.pass_number, user.username)
    return _to_out(p, db)


@router.post("/{pass_id}/unblock", response_model=PassOut)
def unblock_pass(
    pass_id: int,
    body: PassUnblockRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin")),
):
    p = db.get(Pass, pass_id)
    if p is None:
        raise HTTPException(status_code=404, detail="Пропуск не найден")
    assert_admin_password(db, body.admin_password)
    p.status = "активен"
    p.block_reason = ""
    db.commit()
    p = (
        db.query(Pass)
        .options(joinedload(Pass.checkpoint))
        .filter(Pass.id == pass_id)
        .first()
    )
    return _to_out(p, db)


@router.delete("/{pass_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pass(
    pass_id: int,
    body: AdminDeleteRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin")),
):
    p = db.get(Pass, pass_id)
    if p is None:
        raise HTTPException(status_code=404, detail="Пропуск не найден")
    assert_admin_password(db, body.admin_password)
    db.delete(p)
    db.commit()
    logger.info("Pass %s deleted by %s", pass_id, user.username)
