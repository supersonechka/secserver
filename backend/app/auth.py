import re
from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt

from app.config import settings

WEAK_PASSWORDS = frozenset(
    {
        "password",
        "password1",
        "password123",
        "12345678",
        "123456789",
        "qwerty123",
        "admin123",
        "operator123",
        "viewer123",
        "физбезопасность",
        "пропуск123",
    }
)


def validate_password_strength(password: str) -> None:
    """Пароль: буквы, цифры, спецсимвол, не из списка простых."""
    if len(password) < 8:
        raise ValueError("Пароль должен быть не короче 8 символов")
    if not re.search(r"[a-zA-Zа-яА-ЯёЁ]", password):
        raise ValueError("Пароль должен содержать хотя бы одну букву")
    if not re.search(r"\d", password):
        raise ValueError("Пароль должен содержать хотя бы одну цифру")
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-\[\]\\;/+=]", password):
        raise ValueError("Пароль должен содержать хотя бы один специальный символ")
    if password.lower() in WEAK_PASSWORDS:
        raise ValueError("Пароль слишком простой, выберите более надёжный")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(*, user_id: int, username: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
    except JWTError as exc:
        raise ValueError("Invalid token") from exc
