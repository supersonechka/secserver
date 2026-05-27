"""Логика пропускного режима: проверка пропуска и оповещение охраны."""
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import AccessEvent, Incident, Pass, SecurityObject, User
from app.services.checkpoints import is_checkpoint
from app.services.passes import checkpoint_ids_for_pass, checkpoint_names_for_pass

logger = logging.getLogger(__name__)


def validate_passage(
    db: Session,
    *,
    pass_number: str,
    checkpoint_id: int,
    direction: str,
    operator: User | None,
) -> tuple[AccessEvent, Incident | None]:
    now = datetime.now(timezone.utc)
    checkpoint = db.get(SecurityObject, checkpoint_id)
    if checkpoint is None:
        raise ValueError("КПП не найден")

    pass_row = (
        db.query(Pass).filter(Pass.pass_number == pass_number.strip().upper()).first()
    )

    allowed = False
    denial_reason = ""
    incident: Incident | None = None
    incident_type = ""
    level = 4

    if pass_row is None:
        denial_reason = "Пропуск не найден в системе"
        incident_type = "Несанкционированный проход"
        level = 5
    elif pass_row.status == "заблокирован":
        denial_reason = pass_row.block_reason or "Пропуск заблокирован"
        incident_type = "Использование заблокированного пропуска"
        level = 5
    elif pass_row.status == "истёк":
        denial_reason = "Срок действия пропуска истёк"
        incident_type = "Просроченный пропуск"
        level = 4
    elif pass_row.valid_until and pass_row.valid_until.replace(tzinfo=timezone.utc) < now:
        pass_row.status = "истёк"
        denial_reason = "Срок действия пропуска истёк"
        incident_type = "Просроченный пропуск"
        level = 4
    elif not is_checkpoint(checkpoint):
        denial_reason = "Объект не является контрольно-пропускным пунктом"
        incident_type = "Проход через неразрешённый пункт"
        level = 3
    elif checkpoint_id not in checkpoint_ids_for_pass(pass_row):
        allowed_names = checkpoint_names_for_pass(db, pass_row)
        allowed_label = ", ".join(allowed_names) if allowed_names else "не указаны"
        denial_reason = (
            f"КПП не доступен по данному пропуску. Некорректный вход: пропуск действует на "
            f"«{allowed_label}», попытка прохода через «{checkpoint.name}»"
        )
        incident_type = "Проход через неразрешённый КПП"
        level = 4
    else:
        allowed = True
        denial_reason = ""

    if not allowed:
        title = f"{incident_type}: {pass_number}"
        description = (
            f"КПП: {checkpoint.name} ({checkpoint.location}). "
            f"Направление: {direction}. Причина отказа: {denial_reason}. "
            f"Владелец: {pass_row.holder_name if pass_row else 'неизвестен'}."
        )
        incident = Incident(
            title=title[:255],
            incident_type=incident_type,
            level=level,
            status="Открыт",
            description=description,
            security_object_id=checkpoint_id,
            reporter_id=operator.id if operator else None,
            extra={"pass_number": pass_number, "direction": direction, "rgr": True},
        )
        db.add(incident)
        db.flush()
        logger.warning(
            "Access denied at checkpoint %s for pass %s: %s",
            checkpoint_id,
            pass_number,
            denial_reason,
        )

    event = AccessEvent(
        pass_id=pass_row.id if pass_row else None,
        pass_number_scanned=pass_number.strip().upper(),
        checkpoint_id=checkpoint_id,
        direction=direction,
        event_time=now,
        allowed=allowed,
        denial_reason=denial_reason,
        incident_id=incident.id if incident else None,
        operator_id=operator.id if operator else None,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    if incident:
        db.refresh(incident)
    return event, incident
