"""Определение контрольно-пропускных пунктов."""
from app.models import SecurityObject

KPP_TYPE_KEYWORD = "пропускной"


def is_checkpoint(obj: SecurityObject) -> bool:
    t = (obj.type or "").lower()
    return KPP_TYPE_KEYWORD in t or "кпп" in t
