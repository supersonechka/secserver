import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql://physsec:physsec@localhost:5432/physsec_test",
)
os.environ.setdefault("JWT_SECRET", "test-secret-key-for-ci-only")

from app.auth import create_access_token  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    from app.database import Base, SessionLocal, engine
    from app.seed import run_seed

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    run_seed(db)
    db.close()
    yield


def _admin_headers():
    r = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_register_rejects_extra_role_field():
    r = client.post(
        "/api/auth/register",
        json={
            "email": "hack@example.com",
            "username": "hacker01",
            "password": "SecurePass1!",
            "registration_code": "EMP-AAAAAA",
            "role": "admin",
        },
    )
    assert r.status_code == 422


def test_invalid_username_rejected():
    r = client.post(
        "/api/auth/login",
        json={"username": "admin'; DROP TABLE users;--", "password": "admin123"},
    )
    assert r.status_code == 422


def test_search_sql_injection_pattern_rejected():
    headers = _admin_headers()
    r = client.get(
        "/api/security-objects",
        headers=headers,
        params={"search": "test'; DROP TABLE security_object;--"},
    )
    assert r.status_code == 422


def test_role_tampering_in_jwt_rejected():
    from app.database import SessionLocal
    from app.models import User

    db = SessionLocal()
    viewer = db.query(User).filter(User.username == "viewer").first()
    db.close()
    assert viewer is not None

    forged = create_access_token(
        user_id=viewer.id,
        username=viewer.username,
        role="admin",
    )
    r = client.get(
        "/api/security-objects",
        headers={"Authorization": f"Bearer {forged}"},
    )
    assert r.status_code == 401


def test_employee_invite_rejects_admin_role():
    headers = _admin_headers()
    r = client.post(
        "/api/employees",
        headers=headers,
        json={"full_name": "Тестов Тест", "role": "admin"},
    )
    assert r.status_code == 422
