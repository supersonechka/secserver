import json
import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql://physsec:physsec@localhost:5432/physsec_test",
)
os.environ.setdefault("JWT_SECRET", "test-secret-key-for-ci-only")

from app.main import app  # noqa: E402

client = TestClient(app)


def delete_with_admin_password(url: str, headers: dict, password: str = "admin123"):
    return client.request(
        "DELETE",
        url,
        headers={**headers, "Content-Type": "application/json"},
        content=json.dumps({"admin_password": password}),
    )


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


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_login_and_crud():
    r = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert r.status_code == 200
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    r = client.get("/api/security-objects", headers=headers)
    assert r.status_code == 200
    assert r.json()["total"] >= 1

    r = client.post(
        "/api/security-objects",
        headers=headers,
        json={
            "name": "Тестовый КПП",
            "type": "контрольно-пропускной пункт",
            "location": "Тест",
            "status": "активен",
            "personnel_count": 1,
            "equipment": ["камера"],
            "description": "pytest",
        },
    )
    assert r.status_code == 201
    obj_id = r.json()["id"]

    r = delete_with_admin_password(f"/api/security-objects/{obj_id}", headers)
    assert r.status_code == 204


def test_unauthorized():
    r = client.get("/api/security-objects")
    assert r.status_code == 401


def test_viewer_cannot_create():
    r = client.post(
        "/api/auth/login",
        json={"username": "viewer", "password": "viewer123"},
    )
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    r = client.post(
        "/api/security-objects",
        headers=headers,
        json={
            "name": "X",
            "type": "пост охраны",
            "location": "X",
            "status": "активен",
            "personnel_count": 0,
            "equipment": [],
            "description": "",
        },
    )
    assert r.status_code == 403


def test_admin_delete_access_event_requires_password():
    r = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    r = client.get("/api/access-events", headers=headers)
    assert r.status_code == 200
    items = r.json()["items"]
    assert items, "journal should have seeded events"
    event_id = items[0]["id"]

    r = delete_with_admin_password(
        f"/api/access-events/{event_id}",
        headers,
        password="wrong-password",
    )
    assert r.status_code == 403

    r = delete_with_admin_password(f"/api/access-events/{event_id}", headers)
    assert r.status_code == 204

    r = client.get("/api/access-events", headers=headers)
    ids = [e["id"] for e in r.json()["items"]]
    assert event_id not in ids


def test_pass_multiple_checkpoints():
    r = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    r = client.get("/api/passes/checkpoints", headers=headers)
    assert r.status_code == 200
    cps = r.json()
    assert len(cps) >= 2, "need at least 2 checkpoints in seed"
    cp_ids = [cps[0]["id"], cps[1]["id"]]

    r = client.post(
        "/api/passes",
        headers=headers,
        json={
            "pass_number": "P-MULTI-99",
            "holder_name": "Тест Мульти КПП",
            "holder_type": "сотрудник",
            "pass_type": "постоянный",
            "checkpoint_ids": cp_ids,
        },
    )
    assert r.status_code == 201
    body = r.json()
    assert set(body["checkpoint_ids"]) == set(cp_ids)

    r = client.post(
        "/api/access-events/register",
        headers=headers,
        json={
            "pass_number": "P-MULTI-99",
            "checkpoint_id": cp_ids[0],
            "direction": "вход",
        },
    )
    assert r.status_code == 201
    assert r.json()["allowed"] is True

    r = client.post(
        "/api/access-events/register",
        headers=headers,
        json={
            "pass_number": "P-MULTI-99",
            "checkpoint_id": cp_ids[1],
            "direction": "вход",
        },
    )
    assert r.status_code == 201
    assert r.json()["allowed"] is True

    other = next(c for c in cps if c["id"] not in cp_ids)
    r = client.post(
        "/api/access-events/register",
        headers=headers,
        json={
            "pass_number": "P-MULTI-99",
            "checkpoint_id": other["id"],
            "direction": "вход",
        },
    )
    assert r.status_code == 201
    assert r.json()["allowed"] is False

    delete_with_admin_password("/api/passes/" + str(body["id"]), headers)


def test_admin_can_edit_pass():
    admin = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    admin_headers = {"Authorization": f"Bearer {admin.json()['access_token']}"}

    operator = client.post(
        "/api/auth/login",
        json={"username": "operator", "password": "operator123"},
    )
    op_headers = {"Authorization": f"Bearer {operator.json()['access_token']}"}

    cps = client.get("/api/passes/checkpoints", headers=admin_headers).json()
    cp_id = cps[0]["id"]

    created = client.post(
        "/api/passes",
        headers=admin_headers,
        json={
            "pass_number": "P-EDIT-01",
            "holder_name": "До редактирования",
            "holder_type": "сотрудник",
            "pass_type": "постоянный",
            "checkpoint_ids": [cp_id],
        },
    )
    assert created.status_code == 201
    pass_id = created.json()["id"]

    denied = client.put(
        f"/api/passes/{pass_id}",
        headers=op_headers,
        json={"holder_name": "Оператор не должен"},
    )
    assert denied.status_code == 403

    updated = client.put(
        f"/api/passes/{pass_id}",
        headers=admin_headers,
        json={
            "holder_name": "После редактирования",
            "checkpoint_ids": [cp_id],
        },
    )
    assert updated.status_code == 200
    assert updated.json()["holder_name"] == "После редактирования"

    delete_with_admin_password(f"/api/passes/{pass_id}", admin_headers)


def test_suggest_pass_numbers():
    r = client.post(
        "/api/auth/login",
        json={"username": "operator", "password": "operator123"},
    )
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    r = client.get(
        "/api/passes/suggest-numbers",
        headers=headers,
        params={"pass_type": "постоянный", "count": 3},
    )
    assert r.status_code == 200
    body = r.json()
    assert len(body["suggestions"]) >= 1
    assert body["default"] == body["suggestions"][0]
    assert body["default"].startswith("P-")


def test_employee_invite_and_register():
    admin = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    admin_headers = {"Authorization": f"Bearer {admin.json()['access_token']}"}

    created = client.post(
        "/api/employees",
        headers=admin_headers,
        json={"full_name": "Петров Пётр Петрович", "role": "operator"},
    )
    assert created.status_code == 201
    invite = created.json()
    assert invite["full_name"] == "Петров Пётр Петрович"
    assert invite["registration_code"].startswith("EMP-")
    assert invite["is_used"] is False

    viewer = client.post(
        "/api/auth/login",
        json={"username": "viewer", "password": "viewer123"},
    )
    viewer_headers = {"Authorization": f"Bearer {viewer.json()['access_token']}"}
    denied = client.get("/api/employees", headers=viewer_headers)
    assert denied.status_code == 403

    bad_register = client.post(
        "/api/auth/register",
        json={
            "email": "petrov@example.com",
            "username": "petrov_pp",
            "password": "SecurePass1!",
            "registration_code": "EMP-INVALID",
        },
    )
    assert bad_register.status_code == 422

    registered = client.post(
        "/api/auth/register",
        json={
            "email": "petrov@example.com",
            "username": "petrov_pp",
            "password": "SecurePass1!",
            "registration_code": invite["registration_code"],
        },
    )
    assert registered.status_code == 200
    assert "код" in registered.json()["message"].lower()

    from app.database import SessionLocal
    from app.models import PendingRegistration

    db = SessionLocal()
    pending = (
        db.query(PendingRegistration)
        .filter(PendingRegistration.email == "petrov@example.com")
        .first()
    )
    assert pending is not None
    code = pending.verification_code
    db.close()

    verified = client.post(
        "/api/auth/verify-email",
        json={"email": "petrov@example.com", "code": code},
    )
    assert verified.status_code == 200
    assert verified.json()["user"]["role"] == "operator"
    assert verified.json()["user"]["full_name"] == "Петров Пётр Петрович"
    assert verified.json()["access_token"]

    login = client.post(
        "/api/auth/login",
        json={"username": "petrov_pp", "password": "SecurePass1!"},
    )
    assert login.status_code == 200

    reused = client.post(
        "/api/auth/register",
        json={
            "email": "other@example.com",
            "username": "other_user",
            "password": "SecurePass1!",
            "registration_code": invite["registration_code"],
        },
    )
    assert reused.status_code == 400

    delete_used = client.delete(
        f"/api/employees/{invite['id']}",
        headers=admin_headers,
    )
    assert delete_used.status_code == 400
