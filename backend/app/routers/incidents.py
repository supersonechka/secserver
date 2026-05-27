import logging
import math
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import assert_admin_password, get_current_user, require_roles
from app.models import Incident, SecurityObject, User
from app.schemas import (
    AdminDeleteRequest,
    IncidentCreate,
    IncidentOut,
    IncidentUpdate,
    PaginatedIncidents,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/incidents", tags=["incidents"])


def _to_out(incident: Incident) -> IncidentOut:
    data = IncidentOut.model_validate(incident)
    if incident.security_object:
        data.security_object_name = incident.security_object.name
    return data


@router.get("", response_model=PaginatedIncidents)
def list_incidents(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    status: str | None = None,
    level: int | None = Query(None, ge=1, le=5),
    security_object_id: int | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(Incident).options(joinedload(Incident.security_object))
    if status:
        query = query.filter(Incident.status == status)
    if level is not None:
        query = query.filter(Incident.level == level)
    if security_object_id is not None:
        query = query.filter(Incident.security_object_id == security_object_id)

    query = query.order_by(Incident.detected_at.desc())
    total = query.count()
    items = query.offset((page - 1) * limit).limit(limit).all()
    pages = max(1, math.ceil(total / limit)) if total else 1

    return PaginatedIncidents(
        items=[_to_out(i) for i in items],
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )


@router.get("/{incident_id}", response_model=IncidentOut)
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    incident = (
        db.query(Incident)
        .options(joinedload(Incident.security_object))
        .filter(Incident.id == incident_id)
        .first()
    )
    if incident is None:
        raise HTTPException(status_code=404, detail="Инцидент не найден")
    return _to_out(incident)


@router.post("", response_model=IncidentOut, status_code=status.HTTP_201_CREATED)
def create_incident(
    body: IncidentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "operator")),
):
    if db.get(SecurityObject, body.security_object_id) is None:
        raise HTTPException(status_code=404, detail="Объект охраны не найден")

    data = body.model_dump()
    if data.get("detected_at") is None:
        data["detected_at"] = datetime.now(timezone.utc)

    incident = Incident(**data, reporter_id=user.id)
    db.add(incident)
    db.commit()
    db.refresh(incident)
    incident = (
        db.query(Incident)
        .options(joinedload(Incident.security_object))
        .filter(Incident.id == incident.id)
        .first()
    )
    logger.info("Created incident %s by %s", incident.id, user.username)
    return _to_out(incident)


@router.put("/{incident_id}", response_model=IncidentOut)
def update_incident(
    incident_id: int,
    body: IncidentUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin", "operator")),
):
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Инцидент не найден")

    updates = body.model_dump(exclude_unset=True)
    if "security_object_id" in updates:
        if db.get(SecurityObject, updates["security_object_id"]) is None:
            raise HTTPException(status_code=404, detail="Объект охраны не найден")

    if updates.get("status") == "Закрыт" and incident.closed_at is None:
        updates["closed_at"] = datetime.now(timezone.utc)

    for key, value in updates.items():
        setattr(incident, key, value)

    db.commit()
    incident = (
        db.query(Incident)
        .options(joinedload(Incident.security_object))
        .filter(Incident.id == incident_id)
        .first()
    )
    logger.info("Updated incident %s by %s", incident_id, user.username)
    return _to_out(incident)


@router.delete("/{incident_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_incident(
    incident_id: int,
    body: AdminDeleteRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin")),
):
    incident = db.get(Incident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Инцидент не найден")
    assert_admin_password(db, body.admin_password)
    db.delete(incident)
    db.commit()
    logger.info("Deleted incident %s by %s", incident_id, user.username)
