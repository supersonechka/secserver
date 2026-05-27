"""Генерация и проверка 6-значного кода подтверждения email."""
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import settings
from app.models import PendingRegistration


def generate_verification_code() -> str:
    return f"{secrets.randbelow(900000) + 100000:06d}"


def verification_expires_at() -> datetime:
    return datetime.now(timezone.utc) + timedelta(
        minutes=settings.email_verification_expire_minutes
    )


def upsert_pending_registration(
    db: Session,
    *,
    email: str,
    username: str,
    password_hash: str,
    invite_id: int,
) -> PendingRegistration:
    db.query(PendingRegistration).filter(
        (PendingRegistration.email == email)
        | (PendingRegistration.username == username)
    ).delete(synchronize_session=False)

    pending = PendingRegistration(
        email=email,
        username=username,
        password_hash=password_hash,
        verification_code=generate_verification_code(),
        invite_id=invite_id,
        expires_at=verification_expires_at(),
    )
    db.add(pending)
    db.flush()
    return pending


def get_valid_pending(
    db: Session, *, email: str, code: str
) -> PendingRegistration | None:
    now = datetime.now(timezone.utc)
    pending = (
        db.query(PendingRegistration)
        .filter(PendingRegistration.email == email.strip().lower())
        .order_by(PendingRegistration.created_at.desc())
        .first()
    )
    if pending is None:
        return None
    expires = pending.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < now:
        return None
    if pending.verification_code != code.strip():
        return None
    return pending
