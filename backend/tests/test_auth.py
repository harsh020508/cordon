"""Authentication, password hashing and role-based access."""

from __future__ import annotations


def test_register_and_duplicate_email(client):
    payload = {"full_name": "Asha Rao", "email": "  ASHA@Example.COM ", "password": "StrongPass123!"}
    first = client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 201
    assert first.json()["email"] == "asha@example.com"
    assert first.json()["role"] == "learner"
    assert "password_hash" not in first.json()

    dup = client.post("/api/v1/auth/register", json={**payload, "email": "asha@example.com"})
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "EMAIL_EXISTS"


def test_registration_validation(client):
    weak = client.post("/api/v1/auth/register", json={"full_name": "A", "email": "bad-email", "password": "short"})
    assert weak.status_code == 422
    assert weak.json()["error"]["code"] == "VALIDATION_ERROR"


def test_login_success_and_generic_failure(client, learner):
    ok = client.post("/api/v1/auth/login", json={"email": "LEARNER@example.com", "password": "StrongPass123!"})
    assert ok.status_code == 200
    assert client.cookies.get("cordon_session")

    wrong_pw = client.post("/api/v1/auth/login", json={"email": "learner@example.com", "password": "WrongPass123!"})
    missing_email = client.post("/api/v1/auth/login", json={"email": "nobody@example.com", "password": "WrongPass123!"})
    assert wrong_pw.status_code == 401
    assert missing_email.status_code == 401
    assert wrong_pw.json() == missing_email.json()
    assert wrong_pw.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_me_requires_auth_and_logout_invalidates_session(client, learner_headers):
    assert client.get("/api/v1/auth/me", headers=learner_headers).status_code == 200
    assert client.post("/api/v1/auth/logout", headers=learner_headers).status_code == 204
    assert client.get("/api/v1/auth/me", headers=learner_headers).status_code == 401
    assert client.get("/api/v1/auth/me").status_code == 401


def test_learner_cannot_access_admin_routes(client, learner_headers, seeded):
    for path in (
        "/api/v1/admin/overview",
        "/api/v1/admin/scenarios",
        "/api/v1/admin/analytics",
        "/api/v1/admin/users",
    ):
        assert client.get(path, headers=learner_headers).status_code == 403


def test_profile_update(client, learner_headers):
    res = client.patch("/api/v1/auth/me", json={"full_name": "Updated Learner"}, headers=learner_headers)
    assert res.status_code == 200
    assert res.json()["full_name"] == "Updated Learner"
    assert client.patch("/api/v1/auth/me", json={"full_name": "A"}, headers=learner_headers).status_code == 422


def test_admin_can_access_admin_routes(client, admin_headers):
    res = client.get("/api/v1/admin/overview", headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["admin_count"] == 1
