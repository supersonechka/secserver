from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="viewer")
    full_name: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    incidents: Mapped[list["Incident"]] = relationship(back_populates="reporter")
    issued_passes: Mapped[list["Pass"]] = relationship(back_populates="issued_by")
    access_events_operated: Mapped[list["AccessEvent"]] = relationship(
        back_populates="operator"
    )
    created_invites: Mapped[list["EmployeeInvite"]] = relationship(
        back_populates="created_by",
        foreign_keys="EmployeeInvite.created_by_id",
    )


class EmployeeInvite(Base):
    """Приглашение сотрудника: ФИО и код для регистрации."""
    __tablename__ = "employee_invites"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    registration_code: Mapped[str] = mapped_column(
        String(32), unique=True, nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="viewer")
    is_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_by_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    created_by: Mapped["User | None"] = relationship(
        back_populates="created_invites",
        foreign_keys=[created_by_id],
    )
    registered_user: Mapped["User | None"] = relationship(foreign_keys=[user_id])


class PendingRegistration(Base):
    """Ожидание подтверждения email перед созданием учётной записи."""
    __tablename__ = "pending_registrations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    verification_code: Mapped[str] = mapped_column(String(6), nullable=False)
    invite_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("employee_invites.id", ondelete="CASCADE"), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    invite: Mapped["EmployeeInvite"] = relationship()


class SecurityObject(Base):
    __tablename__ = "security_objects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(128), nullable=False)
    location: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="активен")
    personnel_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    equipment: Mapped[list] = mapped_column(ARRAY(String), nullable=False, default=list)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    incidents: Mapped[list["Incident"]] = relationship(back_populates="security_object")
    passes: Mapped[list["Pass"]] = relationship(back_populates="checkpoint")
    access_events: Mapped[list["AccessEvent"]] = relationship(back_populates="checkpoint")


class Incident(Base):
    __tablename__ = "incidents"
    __table_args__ = (
        CheckConstraint("level >= 1 AND level <= 5", name="incident_level_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    incident_type: Mapped[str] = mapped_column(String(128), nullable=False)
    level: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    status: Mapped[str] = mapped_column(String(64), nullable=False, default="Открыт")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    security_object_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("security_objects.id", ondelete="CASCADE"), nullable=False
    )
    reporter_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    extra: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    security_object: Mapped["SecurityObject"] = relationship(back_populates="incidents")
    reporter: Mapped["User | None"] = relationship(back_populates="incidents")
    access_event: Mapped["AccessEvent | None"] = relationship(
        back_populates="incident", uselist=False
    )


class Pass(Base):
    """Пропуск (постоянный / временный)."""
    __tablename__ = "passes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pass_number: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    holder_name: Mapped[str] = mapped_column(String(255), nullable=False)
    holder_type: Mapped[str] = mapped_column(String(64), nullable=False, default="сотрудник")
    pass_type: Mapped[str] = mapped_column(String(32), nullable=False, default="постоянный")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="активен")
    valid_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    checkpoint_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("security_objects.id", ondelete="RESTRICT"), nullable=False
    )
    checkpoint_ids: Mapped[list[int]] = mapped_column(
        ARRAY(Integer), nullable=False, default=list
    )
    issued_by_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    block_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    checkpoint: Mapped["SecurityObject"] = relationship(back_populates="passes")
    issued_by: Mapped["User | None"] = relationship(back_populates="issued_passes")
    access_events: Mapped[list["AccessEvent"]] = relationship(back_populates="pass_ref")


class AccessEvent(Base):
    """Фиксация входа/выхода через КПП."""
    __tablename__ = "access_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pass_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("passes.id", ondelete="SET NULL"), nullable=True
    )
    pass_number_scanned: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    checkpoint_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("security_objects.id", ondelete="RESTRICT"), nullable=False
    )
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    event_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    allowed: Mapped[bool] = mapped_column(nullable=False, default=False)
    denial_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    incident_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True
    )
    operator_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    pass_ref: Mapped["Pass | None"] = relationship(back_populates="access_events")
    checkpoint: Mapped["SecurityObject"] = relationship(back_populates="access_events")
    incident: Mapped["Incident | None"] = relationship(back_populates="access_event")
    operator: Mapped["User | None"] = relationship(back_populates="access_events_operated")
