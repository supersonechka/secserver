"""Валидация ввода, ролей и защита от подозрительных SQL-конструкций."""
import logging
import re

logger = logging.getLogger(__name__)


class InputValidationError(ValueError):
    """Некорректный пользовательский ввод."""


ALLOWED_ROLES = frozenset({"admin", "operator", "viewer"})
ASSIGNABLE_ROLES = frozenset({"viewer", "operator"})

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_SQL_INJECTION_RE = re.compile(
    r"(\b(union|select|insert|update|delete|drop|alter|create|exec|execute)\b"
    r"|--|/\*|\*/|;\s*(drop|delete|update|insert)\b)",
    re.IGNORECASE,
)
USERNAME_RE = re.compile(r"^[a-zA-Z0-9_\-]{3,64}$")
REGISTRATION_CODE_RE = re.compile(r"^EMP-[A-F0-9]{6}$")
PASS_NUMBER_RE = re.compile(r"^[A-Z0-9\-]{3,32}$")


def validate_role(role: str, *, assignable_only: bool = False) -> str:
    """Проверка роли из БД или тела запроса (защита от подмены admin и т.п.)."""
    if role not in ALLOWED_ROLES:
        raise InputValidationError("Недопустимая роль")
    if assignable_only and role not in ASSIGNABLE_ROLES:
        raise InputValidationError("Роль может быть только viewer или operator")
    return role


def assert_token_role_matches_db(token_role: str | None, db_role: str, user_id: int) -> None:
    """Сверка роли в JWT с ролью в БД — отклонение подмены в payload."""
    if token_role is None:
        return
    if token_role not in ALLOWED_ROLES or token_role != db_role:
        logger.warning(
            "Role tampering attempt: user_id=%s token_role=%r db_role=%r",
            user_id,
            token_role,
            db_role,
        )
        raise ValueError("Role mismatch")


def _invalid(field_name: str, message: str) -> InputValidationError:
    return InputValidationError(f"{field_name}: {message}" if field_name else message)


def validate_safe_text(
    value: str,
    *,
    field_name: str = "поле",
    min_length: int = 1,
    max_length: int = 255,
    allow_newlines: bool = False,
    check_sql_patterns: bool = True,
) -> str:
    if not isinstance(value, str):
        raise _invalid(field_name, "ожидается строка")
    cleaned = value.strip()
    if _CONTROL_CHARS.search(cleaned):
        raise _invalid(field_name, "недопустимые управляющие символы")
    if not allow_newlines and re.search(r"[\r\n]", cleaned):
        raise _invalid(field_name, "переносы строк не допускаются")
    if check_sql_patterns and _SQL_INJECTION_RE.search(cleaned):
        raise _invalid(field_name, "недопустимые символы или конструкции")
    if len(cleaned) < min_length:
        raise _invalid(field_name, "слишком короткое значение")
    if len(cleaned) > max_length:
        raise _invalid(field_name, "слишком длинное значение")
    return cleaned


def validate_username(value: str) -> str:
    cleaned = value.strip()
    if not USERNAME_RE.match(cleaned):
        raise InputValidationError(
            "Логин: только латинские буквы, цифры, дефис и подчёркивание (3–64 символа)"
        )
    return cleaned


def validate_registration_code(value: str) -> str:
    cleaned = value.strip().upper()
    if not REGISTRATION_CODE_RE.match(cleaned):
        raise InputValidationError(
            "Код регистрации: формат EMP-XXXXXX (латиница и цифры)"
        )
    return cleaned


def validate_pass_number(value: str) -> str:
    cleaned = value.strip().upper()
    if not PASS_NUMBER_RE.match(cleaned):
        raise InputValidationError(
            "Номер пропуска: только латинские буквы, цифры и дефис (3–32 символа)"
        )
    return cleaned


def validate_search_query(value: str, *, max_length: int = 100) -> str:
    return validate_safe_text(
        value,
        field_name="Поисковый запрос",
        min_length=1,
        max_length=max_length,
        check_sql_patterns=True,
    )


def escape_ilike(value: str) -> str:
    """Экранирование % и _ для безопасного ILIKE (параметризованный запрос)."""
    return (
        value.replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )


def ilike_contains(column, raw_search: str):
    """Параметризованный ILIKE с экранированием подстановочных символов."""
    safe = escape_ilike(validate_search_query(raw_search))
    pattern = f"%{safe}%"
    return column.ilike(pattern, escape="\\")
