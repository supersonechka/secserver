import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_roles
from app.models import EmployeeInvite, User
from app.schemas import EmployeeInviteCreate, EmployeeInviteOut
from app.security import validate_role, validate_safe_text, InputValidationError
from app.services.employee_invites import generate_registration_code

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/employees", tags=["employees"])


@router.get("", response_model=list[EmployeeInviteOut])
def list_employee_invites(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
):
    rows = (
        db.query(EmployeeInvite)
        .order_by(EmployeeInvite.created_at.desc())
        .all()
    )
    return [EmployeeInviteOut.model_validate(r) for r in rows]


@router.post("", response_model=EmployeeInviteOut, status_code=status.HTTP_201_CREATED)
def create_employee_invite(
    body: EmployeeInviteCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    try:
        validate_role(body.role, assignable_only=True)
    except InputValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    invite = EmployeeInvite(
        full_name=validate_safe_text(
            body.full_name, field_name="ФИО", min_length=2, max_length=255
        ),
        registration_code=generate_registration_code(db),
        role=body.role,
        created_by_id=admin.id,
    )
    db.add(invite)
    db.commit()
    db.refresh(invite)
    logger.info(
        "Employee invite created for %s by %s, code %s",
        invite.full_name,
        admin.username,
        invite.registration_code,
    )
    return EmployeeInviteOut.model_validate(invite)


@router.delete("/{invite_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee_invite(
    invite_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
):
    invite = db.get(EmployeeInvite, invite_id)
    if invite is None:
        raise HTTPException(status_code=404, detail="Приглашение не найдено")
    if invite.is_used:
        raise HTTPException(
            status_code=400,
            detail="Нельзя удалить приглашение: сотрудник уже зарегистрировался",
        )
    db.delete(invite)
    db.commit()
