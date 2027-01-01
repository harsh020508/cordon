"""Test fixtures with an isolated SQLite database and seeded content."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_DB = Path(__file__).resolve().parent / "test_cordon.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB}"
os.environ["RATE_LIMIT_AUTH"] = "1000/minute"
os.environ["RATE_LIMIT_ANALYSIS"] = "1000/minute"
os.environ["RATE_LIMIT_DETECTION"] = "1000/minute"
os.environ["ENVIRONMENT"] = "test"

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Scenario, User  # noqa: E402
from app.seed import seed_resources, seed_scenarios  # noqa: E402
from app.security import hash_password  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def db_session():
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def learner(client):
    res = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Test Learner", "email": "learner@example.com", "password": "StrongPass123!"},
    )
    assert res.status_code == 201
    return res.json()


@pytest.fixture()
def learner_headers(client, learner):
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "learner@example.com", "password": "StrongPass123!"},
    )
    assert res.status_code == 200
    token = client.cookies.get("cordon_session")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(client, db_session):
    db_session.add(User(
        full_name="Test Admin",
        email="admin@example.com",
        password_hash=hash_password("AdminPass123!"),
        role="admin",
    ))
    db_session.commit()
    res = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    assert res.status_code == 200
    token = client.cookies.get("cordon_session")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def seeded(client, db_session):
    seed_scenarios(db_session)
    seed_resources(db_session)
    db_session.commit()
    return db_session.query(Scenario).all()
