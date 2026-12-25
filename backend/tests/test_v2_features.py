"""Tests covering v2 features: JWT revocation, password reset, RF model, 30 scenarios,
gamification, deepfake awareness, leaderboard privacy and upgraded admin controls.
"""

from __future__ import annotations

from app.seed_extra import seed_achievements, seed_deepfake_cases, seed_extra_scenarios


def _seed_v2(db_session):
    seed_extra_scenarios(db_session)
    seed_achievements(db_session)
    seed_deepfake_cases(db_session)
    db_session.commit()


def test_thirty_scenarios_across_six_categories(seeded, db_session):
    from app.models import Scenario

    _seed_v2(db_session)
    rows = db_session.query(Scenario).filter(Scenario.status == "published").all()
    assert len(rows) == 30
    by_cat: dict[str, int] = {}
    for s in rows:
        by_cat[s.category] = by_cat.get(s.category, 0) + 1
    assert len(by_cat) == 6
    for cat, count in by_cat.items():
        assert count == 5, f"{cat} expected 5, got {count}"


def test_security_headers_present(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert "Referrer-Policy" in res.headers
    assert "Content-Security-Policy" in res.headers


def test_password_reset_flow_and_jwt_revocation(client, learner):
    # Request token
    req = client.post("/api/v1/auth/password-reset/request", json={"email": learner["email"]})
    assert req.status_code == 200
    token = req.json()["dev_reset_token"]
    assert token

    # Confirm reset
    confirm = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": token, "new_password": "NewStrongPass99!"},
    )
    assert confirm.status_code == 200

    # Token cannot be reused
    reuse = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": token, "new_password": "AnotherPass99!"},
    )
    assert reuse.status_code == 400

    # Old password fails, new password succeeds and issues JWT
    assert client.post("/api/v1/auth/login", json={"email": learner["email"], "password": "StrongPass123!"}).status_code == 401
    login = client.post("/api/v1/auth/login", json={"email": learner["email"], "password": "NewStrongPass99!"})
    assert login.status_code == 200
    jwt_cookie = client.cookies.get("cordon_session")
    assert jwt_cookie and jwt_cookie.count(".") == 2

    # Logout revokes JWT jti even if replayed via Authorization header
    assert client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {jwt_cookie}"}).status_code == 204
    assert client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {jwt_cookie}"}).status_code == 401


def test_dual_model_analysis_and_catalog(client, learner_headers):
    catalog = client.get("/api/v1/analysis/models")
    assert catalog.status_code == 200
    names = {m["model_name"] for m in catalog.json()["models"]}
    assert "logistic_regression" in names
    assert "random_forest" in names

    res = client.post(
        "/api/v1/analysis",
        json={
            "message_body": "URGENT: confirm your password and OTP at https://verify.example.com now. Do not tell anyone.",
            "model_choice": "ensemble",
            "save_to_history": True,
        },
        headers=learner_headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert 0 <= body["risk_score"] <= 100
    assert body["risk_level"] in {"low", "medium", "high"}
    assert body["classification"] in {"likely_phishing", "suspicious", "likely_legitimate"}
    assert len(body["model_comparison"]) == 2
    assert len(body["highlights"]) >= 1
    assert body["indicator_groups"]["urgency"] >= 1


def test_deepfake_module_gamification_and_leaderboard(client, seeded, db_session, learner_headers):
    _seed_v2(db_session)
    langs = client.get("/api/v1/deepfake/languages").json()
    assert len(langs) == 17
    available = [l for l in langs if l["available"]]
    assert len(available) >= 1
    assert any(l["code"] == "en" for l in available)

    # Every unavailable language must honestly report zero generated items
    for l in langs:
        if not l["available"]:
            assert l["total_count"] == 0
            assert l["status"] in {"planned", "pending_tts"}

    # Verify available_only filter returns only playable audio languages
    playable_only = client.get("/api/v1/deepfake/languages?available_only=true").json()
    assert len(playable_only) >= 1
    assert all(l["available"] and l["voice_count"] == 10 for l in playable_only)

    cases = client.get("/api/v1/deepfake?lang=en", headers=learner_headers).json()
    assert len(cases) == 10
    assert all(c["media_type"] == "voice" for c in cases)

    first_id = cases[0]["id"]
    detail = client.get(f"/api/v1/deepfake/{first_id}?lang=en", headers=learner_headers).json()
    assert all("is_correct" not in o for o in detail["options"])
    assert len(detail["sign_choices"]) >= 2

    attempt = client.post(
        f"/api/v1/deepfake/{first_id}/attempt",
        json={
            "selected_key": "B",
            "language_code": "en",
            "verdict": "ai_generated",
            "trust_decision": "no",
            "selected_signs": detail["sign_choices"][:2],
        },
        headers=learner_headers,
    )
    assert attempt.status_code == 200
    body = attempt.json()
    assert body["is_correct"] is True
    assert body["verdict_correct"] is True
    assert body["trust_correct"] is True
    assert body["xp_earned"] > 0
    assert body["score"] >= 80

    # Complete a second case in Hindi to verify multilingual progress + achievement
    second_id = cases[1]["id"]
    hi_detail = client.get(f"/api/v1/deepfake/{second_id}?lang=hi", headers=learner_headers).json()
    assert hi_detail["title"]
    hi_attempt = client.post(
        f"/api/v1/deepfake/{second_id}/attempt",
        json={
            "selected_key": "B",
            "language_code": "hi",
            "verdict": "ai_generated",
            "trust_decision": "no",
            "selected_signs": hi_detail["sign_choices"][:1],
        },
        headers=learner_headers,
    )
    assert hi_attempt.status_code == 200

    dup = client.post(
        f"/api/v1/deepfake/{first_id}/attempt",
        json={"selected_key": "A", "language_code": "en"},
        headers=learner_headers,
    )
    assert dup.status_code == 200
    assert dup.json()["duplicate"] is True

    progress = client.get("/api/v1/deepfake/progress", headers=learner_headers).json()
    assert progress["total_completed"] == 2
    assert progress["total_cases"] == 10
    assert progress["voice_completed"] == 2
    assert "en" in progress["languages_practised"]

    gam = client.get("/api/v1/gamification/me", headers=learner_headers).json()
    assert gam["xp"] > 0
    assert len(gam["achievements"]) == 10
    assert len(gam["challenges"]) == 5
    assert any(c["id"] == "multilingual-drill" for c in gam["challenges"])

    board = client.get("/api/v1/leaderboard", headers=learner_headers).json()
    assert len(board["entries"]) == 1
    assert "email" not in board["entries"][0]


def test_admin_user_update_and_delete_scenario(client, seeded, db_session, admin_headers, learner):
    _seed_v2(db_session)
    # Toggle learner active status
    patch = client.patch(
        f"/api/v1/admin/users/{learner['id']}",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert patch.status_code == 200
    assert patch.json()["is_active"] is False

    # Delete a scenario
    sid = seeded[0].id
    assert client.delete(f"/api/v1/admin/scenarios/{sid}", headers=admin_headers).status_code == 204
    assert client.get(f"/api/v1/scenarios/{sid}").status_code == 404

    analytics = client.get("/api/v1/admin/analytics", headers=admin_headers).json()
    assert "common_mistakes" in analytics
    assert "analysis_stats" in analytics
