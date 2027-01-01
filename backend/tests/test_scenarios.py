"""Scenario catalogue, server-side scoring, idempotency and dashboard."""

from __future__ import annotations


def test_seeded_content_meets_prd_targets(seeded):
    categories = {s.category for s in seeded}
    difficulties = [s.difficulty for s in seeded]
    assert len(seeded) >= 12
    assert len(categories) >= 4
    assert difficulties.count("beginner") >= 3
    assert difficulties.count("intermediate") >= 5
    assert difficulties.count("advanced") >= 4
    for s in seeded:
        assert len(s.options) >= 2
        assert sum(1 for o in s.options if o.is_correct) == 1
        assert len(s.indicators) >= 2
        assert len(s.recommended_action) > 10


def test_catalogue_filters_and_hides_answer_key(client, seeded, learner_headers):
    listing = client.get("/api/v1/scenarios?category=smishing&difficulty=beginner", headers=learner_headers)
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    scenario_id = listing.json()["items"][0]["id"]

    detail = client.get(f"/api/v1/scenarios/{scenario_id}", headers=learner_headers)
    assert detail.status_code == 200
    body = detail.json()
    assert "indicators" not in body
    assert "recommended_action" not in body
    assert all("is_correct" not in o and "feedback" not in o for o in body["options"])

    search = client.get("/api/v1/scenarios?q=parcel")
    assert search.status_code == 200
    assert search.json()["total"] >= 2


def test_unpublished_scenario_hidden_from_learners(client, seeded, admin_headers):
    created = client.post(
        "/api/v1/admin/scenarios",
        json={
            "title": "Draft Only Scenario",
            "description": "A draft scenario that must not appear in the learner catalogue.",
            "category": "phishing",
            "difficulty": "beginner",
            "fictional_context": "This is a fictional training context for a private draft.",
            "message_content": "URGENT: verify your account at https://example.com/now",
            "decision_prompt": "What should you do?",
            "recommended_action": "Verify independently through the official channel.",
            "status": "draft",
            "options": [
                {"option_key": "A", "option_text": "Ignore the link.", "is_correct": True, "feedback": "Good choice."},
                {"option_key": "B", "option_text": "Click the link.", "is_correct": False, "feedback": "Unsafe."},
            ],
            "indicators": [
                {"indicator_text": "Urgent wording", "explanation": "Adds pressure."},
                {"indicator_text": "Link wording", "explanation": "Unknown destination."},
            ],
        },
        headers=admin_headers,
    )
    assert created.status_code == 201
    scenario_id = created.json()["id"]
    assert client.get(f"/api/v1/scenarios/{scenario_id}").status_code == 404
    assert scenario_id not in [s["id"] for s in client.get("/api/v1/scenarios").json()["items"]]


def test_correct_and_incorrect_scoring_and_idempotency(client, seeded, learner_headers):
    from app.database import SessionLocal
    from app.models import ScenarioOption

    db = SessionLocal()
    try:
        first = seeded[0]
        correct = db.query(ScenarioOption).filter(
            ScenarioOption.scenario_id == first.id, ScenarioOption.is_correct.is_(True)
        ).first()
        incorrect = db.query(ScenarioOption).filter(
            ScenarioOption.scenario_id == first.id, ScenarioOption.is_correct.is_(False)
        ).first()
        correct_id, incorrect_id, first_id = correct.id, incorrect.id, first.id
    finally:
        db.close()

    bad = client.post(f"/api/v1/scenarios/{first_id}/attempts", json={"option_id": incorrect_id}, headers=learner_headers)
    assert bad.status_code == 200
    assert bad.json()["score"] == 0
    assert bad.json()["is_correct"] is False
    assert len(bad.json()["warning_signs"]) >= 2
    assert bad.json()["explanation"]
    assert bad.json()["recommended_action"]

    retry = client.post(f"/api/v1/scenarios/{first_id}/attempts", json={"option_id": correct_id}, headers=learner_headers)
    assert retry.status_code == 200
    assert retry.json()["duplicate"] is True
    assert retry.json()["score"] == 0
    assert retry.json()["selected_option_id"] == incorrect_id

    dashboard = client.get("/api/v1/dashboard", headers=learner_headers).json()
    assert dashboard["completed"] == 1
    assert dashboard["correct"] == 0
    assert dashboard["accuracy"] == 0.0
    assert dashboard["total_points"] == 0
    assert dashboard["recommended_next"] is not None

    second = seeded[1]
    db = SessionLocal()
    try:
        good_id = db.query(ScenarioOption).filter(
            ScenarioOption.scenario_id == second.id, ScenarioOption.is_correct.is_(True)
        ).first().id
    finally:
        db.close()
    good = client.post(f"/api/v1/scenarios/{second.id}/attempts", json={"option_id": good_id}, headers=learner_headers)
    assert good.status_code == 200
    assert good.json()["score"] == 100
    assert good.json()["is_correct"] is True

    dashboard = client.get("/api/v1/dashboard", headers=learner_headers).json()
    assert dashboard["completed"] == 2
    assert dashboard["correct"] == 1
    assert dashboard["accuracy"] == 50.0
    assert dashboard["total_points"] == 100
    assert len(client.get("/api/v1/attempts/me", headers=learner_headers).json()["items"]) == 2
    progress = client.get("/api/v1/progress/me", headers=learner_headers).json()
    assert progress["completed"] == 2
    assert any(p["completed"] > 0 for p in progress["progress_over_time"])
    assert len(client.get("/api/v1/recommendations/me", headers=learner_headers).json()["items"]) >= 1


def test_invalid_option_and_unauthenticated_attempt(client, seeded, learner_headers):
    scenario = seeded[0]
    client.cookies.clear()
    assert client.post(
        f"/api/v1/scenarios/{scenario.id}/attempts", json={"option_id": "0" * 36}
    ).status_code == 401
    res = client.post(
        f"/api/v1/scenarios/{scenario.id}/attempts", json={"option_id": "0" * 36}, headers=learner_headers
    )
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "INVALID_OPTION"
