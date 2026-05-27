import logging
import math

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import assert_admin_password, get_current_user, require_roles
from app.models import AccessEvent, User
from app.schemas import (
    AccessEventDeleteRequest,
    AccessEventOut,
    AccessEventRegister,
    PaginatedAccessEvents,
)
from app.services.access_control import validate_passage

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/access-events", tags=["access-events-rgr"])


def _to_out(event: AccessEvent) -> AccessEventOut:
    data = AccessEventOut.model_validate(event)
    if event.checkpoint:
        data.checkpoint_name = event.checkpoint.name
    if event.pass_ref:
        data.holder_name = event.pass_ref.holder_name
    data.guard_notified = event.incident_id is not None
    return data


@router.get("", response_model=PaginatedAccessEvents)
def list_events(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    allowed: bool | None = None,
    checkpoint_id: int | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = (
        db.query(AccessEvent)
        .options(
            joinedload(AccessEvent.checkpoint),
            joinedload(AccessEvent.pass_ref),
        )
        .order_by(AccessEvent.event_time.desc())
    )
    if allowed is not None:
        query = query.filter(AccessEvent.allowed == allowed)
    if checkpoint_id is not None:
        query = query.filter(AccessEvent.checkpoint_id == checkpoint_id)

    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()
    pages = max(1, math.ceil(total / limit)) if total else 1
    return PaginatedAccessEvents(
        items=[_to_out(e) for e in items],
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )


@router.post(
    "/register",
    response_model=AccessEventOut,
    status_code=status.HTTP_201_CREATED,
)
def register_passage(
    body: AccessEventRegister,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "operator")),
):
    try:
        event, incident = validate_passage(
            db,
            pass_number=body.pass_number,
            checkpoint_id=body.checkpoint_id,
            direction=body.direction,
            operator=user,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    event = (
        db.query(AccessEvent)
        .options(
            joinedload(AccessEvent.checkpoint),
            joinedload(AccessEvent.pass_ref),
        )
        .filter(AccessEvent.id == event.id)
        .first()
    )
    out = _to_out(event)
    if incident:
        logger.info(
            "Guard notified: incident %s created for denied pass %s",
            incident.id,
            body.pass_number,
        )
    return out


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_access_event(
    event_id: int,
    body: AccessEventDeleteRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin")),
):
    event = db.get(AccessEvent, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Запись журнала не найдена")

    assert_admin_password(db, body.admin_password)
    db.delete(event)
    db.commit()
    logger.info(
        "Access event %s deleted from journal by admin %s",
        event_id,
        user.username,
    )
