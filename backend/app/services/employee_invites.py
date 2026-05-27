"""Генерация кодов приглашения сотрудников."""
import secrets

from sqlalchemy.orm import Session

from app.models import EmployeeInvite


def generate_registration_code(db: Session) -> str:
    for _ in range(20):
        code = f"EMP-{secrets.token_hex(3).upper()}"
        exists = (
            db.query(EmployeeInvite)
            .filter(EmployeeInvite.registration_code == code)
            .first()
        )
        if not exists:
            return code
    raise RuntimeError("Не удалось сгенерировать уникальный код")
