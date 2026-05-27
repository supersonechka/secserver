"""Загрузка начальных данных из database/db.json."""
import json
import logging
from pathlib import Path

from sqlalchemy.orm import Session

from app.auth import hash_password
from datetime import datetime, timedelta, timezone

from app.config import settings
from app.models import AccessEvent, Incident, Pass, SecurityObject, User
from app.services.access_control import validate_passage
from app.services.checkpoints import is_checkpoint

logger = logging.getLogger(__name__)

DEFAULT_USERS = [
    ("admin", "admin@physsec.local", "admin123", "admin"),
    ("operator", "operator@physsec.local", "operator123", "operator"),
    ("viewer", "viewer@physsec.local", "viewer123", "viewer"),
]

SAMPLE_INCIDENTS = [
    {
        "title": "Сработал датчик периметра",
        "incident_type": "Несанкционированный доступ",
        "level": 4,
        "status": "В работе",
        "description": "Срабатывание датчика на западном периметре, проверка патрулём.",
    },
    {
        "title": "Отказ камеры на КПП",
        "incident_type": "Отказ оборудования",
        "level": 2,
        "status": "Открыт",
        "description": "Камера №3 не передаёт сигнал более 2 часов.",
    },
]


def seed_users(db: Session) -> None:
    for username, email, password, role in DEFAULT_USERS:
        if db.query(User).filter(User.username == username).first():
            continue
        db.add(
            User(
                username=username,
                email=email,
                password_hash=hash_password(password),
                role=role,
                full_name=username.capitalize(),
            )
        )
    db.commit()
    logger.info("Users seeded")


def seed_security_objects(db: Session) -> None:
    if db.query(SecurityObject).count() > 0:
        return

    candidates = [
        Path("/database/db.json"),
        Path(__file__).resolve().parents[2] / "database" / "db.json",
        Path(__file__).resolve().parents[3] / "database" / "db.json",
    ]
    db_path = next((p for p in candidates if p.exists()), None)
    if db_path is None:
        logger.warning("db.json not found in %s", candidates)
        return

    with Path(db_path).open(encoding="utf-8") as f:
        data = json.load(f)

    count = 0
    for item in data.get("securityObjects", []):
        if not item.get("name"):
            continue
        try:
            obj_id = int(item.get("id", 0))
        except (TypeError, ValueError):
            obj_id = 0
        if obj_id > 10000:
            continue

        equipment = item.get("equipment") or []
        if isinstance(equipment, str):
            equipment = [e.strip() for e in equipment.split(",") if e.strip()]

        db.add(
            SecurityObject(
                name=item["name"],
                type=item.get("type", "не указан"),
                location=item.get("location", ""),
                status=item.get("status", "активен"),
                personnel_count=int(item.get("personnelCount") or 0),
                equipment=equipment,
                description=item.get("description") or "",
            )
        )
        count += 1

    db.commit()
    logger.info("Seeded %s security objects", count)


def seed_incidents(db: Session) -> None:
    if db.query(Incident).count() > 0:
        return

    objects = db.query(SecurityObject).limit(5).all()
    if not objects:
        return

    admin = db.query(User).filter(User.role == "admin").first()
    for i, template in enumerate(SAMPLE_INCIDENTS):
        obj = objects[i % len(objects)]
        db.add(
            Incident(
                **template,
                security_object_id=obj.id,
                reporter_id=admin.id if admin else None,
            )
        )
    db.commit()
    logger.info("Sample incidents seeded")


def seed_passes(db: Session) -> None:
    if db.query(Pass).count() > 0:
        return

    checkpoints = [
        o for o in db.query(SecurityObject).all() if is_checkpoint(o)
    ]
    if not checkpoints:
        return

    admin = db.query(User).filter(User.role == "admin").first()
    kpp = checkpoints[0]
    multi_kpp_ids = [c.id for c in checkpoints[: min(3, len(checkpoints))]]
    now = datetime.now(timezone.utc)

    def _pass(**kwargs):
        ids = kwargs.pop("checkpoint_ids", [kpp.id])
        return Pass(
            checkpoint_ids=ids,
            checkpoint_id=ids[0],
            issued_by_id=admin.id if admin else None,
            **kwargs,
        )

    samples = [
        _pass(
            pass_number="P-100001",
            holder_name="Иванов А.С.",
            holder_type="сотрудник",
            pass_type="постоянный",
            status="активен",
            checkpoint_ids=multi_kpp_ids,
        ),
        _pass(
            pass_number="P-100002",
            holder_name="Петрова М.В.",
            holder_type="сотрудник",
            pass_type="постоянный",
            status="активен",
            checkpoint_ids=[kpp.id],
        ),
        _pass(
            pass_number="V-200015",
            holder_name="Сидоров Гость",
            holder_type="посетитель",
            pass_type="временный",
            status="активен",
            valid_until=now + timedelta(days=3),
            checkpoint_ids=[kpp.id],
        ),
        _pass(
            pass_number="P-999999",
            holder_name="Нарушитель Тест",
            holder_type="посетитель",
            pass_type="временный",
            status="заблокирован",
            block_reason="Попытка несанкционированного прохода 15.05.2026",
            valid_until=now + timedelta(days=1),
            checkpoint_ids=[kpp.id],
        ),
    ]
    for p in samples:
        db.add(p)
    db.commit()
    logger.info("Seeded %s passes (RGR)", len(samples))


def seed_access_events(db: Session) -> None:
    """Демо-записи журнала КПП (разрешённые и отказные проходы)."""
    if db.query(AccessEvent).count() > 0:
        return

    checkpoints = [o for o in db.query(SecurityObject).all() if is_checkpoint(o)]
    if not checkpoints:
        logger.warning("No checkpoints for access events seed")
        return

    operator = (
        db.query(User).filter(User.role == "operator").first()
        or db.query(User).filter(User.role == "admin").first()
    )
    kpp_id = checkpoints[0].id

    scenarios = [
        ("P-100001", "вход"),
        ("P-100002", "вход"),
        ("P-100002", "выход"),
        ("V-200015", "вход"),
        ("P-999999", "вход"),  # заблокированный пропуск → отказ + инцидент
        ("X-000000", "вход"),  # неизвестный номер → отказ + инцидент
    ]

    for pass_number, direction in scenarios:
        validate_passage(
            db,
            pass_number=pass_number,
            checkpoint_id=kpp_id,
            direction=direction,
            operator=operator,
        )

    logger.info("Seeded %s access events (journal)", len(scenarios))


def seed_bootstrap_admin(db: Session) -> None:
    """Создать первого администратора из переменных окружения (production)."""
    if db.query(User).count() > 0:
        return
    username = settings.admin_username.strip()
    password = settings.admin_password
    email = settings.admin_email.strip() or f"{username}@local"
    if not username or not password:
        logger.warning(
            "No users in database and ADMIN_USERNAME/ADMIN_PASSWORD not set — "
            "create an admin via registration or set bootstrap env vars"
        )
        return
    db.add(
        User(
            username=username,
            email=email,
            password_hash=hash_password(password),
            role="admin",
            full_name=username,
        )
    )
    db.commit()
    logger.info("Bootstrap admin user %s created", username)


def run_seed(db: Session) -> None:
    if settings.seed_demo_data:
        seed_users(db)
        seed_security_objects(db)
        seed_incidents(db)
        seed_passes(db)
        seed_access_events(db)
        return

    seed_bootstrap_admin(db)
    if settings.seed_initial_objects:
        seed_security_objects(db)
