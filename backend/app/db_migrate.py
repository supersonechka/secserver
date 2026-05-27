"""Лёгкие миграции схемы без Alembic (для локальной разработки)."""
import logging

from sqlalchemy import inspect, text

logger = logging.getLogger(__name__)


def migrate_pass_multi_checkpoints(engine) -> None:
    insp = inspect(engine)
    if not insp.has_table("passes"):
        return

    cols = {c["name"] for c in insp.get_columns("passes")}
    if "checkpoint_ids" in cols:
        return

    with engine.begin() as conn:
        conn.execute(
            text(
                "ALTER TABLE passes "
                "ADD COLUMN checkpoint_ids INTEGER[] NOT NULL DEFAULT '{}'"
            )
        )
        conn.execute(
            text(
                "UPDATE passes "
                "SET checkpoint_ids = ARRAY[checkpoint_id] "
                "WHERE checkpoint_ids IS NULL OR checkpoint_ids = '{}'"
            )
        )
    logger.info("Migration: passes.checkpoint_ids added and backfilled")


def migrate_employees(engine) -> None:
    insp = inspect(engine)

    if insp.has_table("users"):
        cols = {c["name"] for c in insp.get_columns("users")}
        if "full_name" not in cols:
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "ALTER TABLE users "
                        "ADD COLUMN full_name VARCHAR(255) NOT NULL DEFAULT ''"
                    )
                )
                conn.execute(
                    text(
                        "UPDATE users SET full_name = username "
                        "WHERE full_name IS NULL OR full_name = ''"
                    )
                )
            logger.info("Migration: users.full_name added")

    if not insp.has_table("employee_invites"):
        with engine.begin() as conn:
            conn.execute(
                text(
                    """
                    CREATE TABLE employee_invites (
                        id SERIAL PRIMARY KEY,
                        full_name VARCHAR(255) NOT NULL,
                        registration_code VARCHAR(32) NOT NULL UNIQUE,
                        role VARCHAR(32) NOT NULL DEFAULT 'viewer',
                        is_used BOOLEAN NOT NULL DEFAULT FALSE,
                        user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                        created_by_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                    """
                )
            )
            conn.execute(
                text(
                    "CREATE INDEX ix_employee_invites_code "
                    "ON employee_invites (registration_code)"
                )
            )
        logger.info("Migration: employee_invites table created")


def migrate_email_verification(engine) -> None:
    insp = inspect(engine)
    if insp.has_table("pending_registrations"):
        return

    with engine.begin() as conn:
        conn.execute(
            text(
                """
                CREATE TABLE pending_registrations (
                    id SERIAL PRIMARY KEY,
                    email VARCHAR(255) NOT NULL,
                    username VARCHAR(64) NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    verification_code VARCHAR(6) NOT NULL,
                    invite_id INTEGER NOT NULL REFERENCES employee_invites(id) ON DELETE CASCADE,
                    expires_at TIMESTAMPTZ NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )
        )
        conn.execute(
            text(
                "CREATE INDEX ix_pending_registrations_email "
                "ON pending_registrations (email)"
            )
        )
        conn.execute(
            text(
                "CREATE INDEX ix_pending_registrations_username "
                "ON pending_registrations (username)"
            )
        )
    logger.info("Migration: pending_registrations table created")
