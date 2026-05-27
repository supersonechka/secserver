import logging
import math

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.security import ilike_contains, validate_search_query
from app.deps import assert_admin_password, get_current_user, require_roles
from app.models import SecurityObject, User
from app.schemas import (
    AdminDeleteRequest,
    PaginatedSecurityObjects,
    SecurityObjectCreate,
    SecurityObjectOut,
    SecurityObjectUpdate,
    StatsOut,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/security-objects", tags=["security-objects"])


ALLOWED_SORT = frozenset({"id", "-id", "name", "-name"})


def _apply_filters(query, status: str | None, type_: str | None, search: str | None):
    if status:
        query = query.filter(SecurityObject.status == status)
    if type_:
        query = query.filter(SecurityObject.type == type_)
    if search:
        validate_search_query(search)
        query = query.filter(
            or_(
                ilike_contains(SecurityObject.name, search),
                ilike_contains(SecurityObject.location, search),
            )
        )
    return query


@router.get("", response_model=PaginatedSecurityObjects)
def list_objects(
    page: int = Query(1, ge=1),
    limit: int = Query(12, ge=1, le=100),
    status: str | None = None,
    type: str | None = Query(None, alias="type"),
    search: str | None = None,
    sort: str = Query("-id", description="id, -id, name, -name"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(SecurityObject)
    query = _apply_filters(query, status, type, search)

    if sort not in ALLOWED_SORT:
        raise HTTPException(status_code=422, detail="Недопустимое поле сортировки")

    sort_map = {
        "id": SecurityObject.id.asc(),
        "-id": SecurityObject.id.desc(),
        "name": SecurityObject.name.asc(),
        "-name": SecurityObject.name.desc(),
    }
    query = query.order_by(sort_map[sort])

    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()
    pages = max(1, math.ceil(total / limit)) if total else 1

    return PaginatedSecurityObjects(
        items=[SecurityObjectOut.model_validate(o) for o in items],
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )


@router.get("/stats", response_model=StatsOut)
def statistics(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    objects = db.query(SecurityObject).all()
    by_type: dict[str, int] = {}
    active = maintenance = inactive = 0
    for obj in objects:
        by_type[obj.type] = by_type.get(obj.type, 0) + 1
        if obj.status == "активен":
            active += 1
        elif obj.status == "на ремонте":
            maintenance += 1
        elif obj.status == "неактивен":
            inactive += 1
    return StatsOut(
        total=len(objects),
        active=active,
        maintenance=maintenance,
        inactive=inactive,
        by_type=by_type,
    )


@router.get("/{object_id}", response_model=SecurityObjectOut)
def get_object(
    object_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    obj = db.get(SecurityObject, object_id)
    if obj is None:
        raise HTTPException(status_code=404, detail="Объект не найден")
    return obj


@router.post("", response_model=SecurityObjectOut, status_code=status.HTTP_201_CREATED)
def create_object(
    body: SecurityObjectCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "operator")),
):
    obj = SecurityObject(**body.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    logger.info("Created security object %s by %s", obj.id, user.username)
    return obj


@router.put("/{object_id}", response_model=SecurityObjectOut)
def update_object(
    object_id: int,
    body: SecurityObjectUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "operator")),
):
    obj = db.get(SecurityObject, object_id)
    if obj is None:
        raise HTTPException(status_code=404, detail="Объект не найден")

    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(obj, key, value)
    db.commit()
    db.refresh(obj)
    logger.info("Updated security object %s by %s", obj.id, user.username)
    return obj


@router.delete("/{object_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_object(
    object_id: int,
    body: AdminDeleteRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin")),
):
    obj = db.get(SecurityObject, object_id)
    if obj is None:
        raise HTTPException(status_code=404, detail="Объект не найден")
    assert_admin_password(db, body.admin_password)
    db.delete(obj)
    db.commit()
    logger.info("Deleted security object %s by %s", object_id, user.username)
