"""Admin scenario lifecycle, validation and aggregate analytics."""

from __future__ import annotations

BASE = {
    "title": "Admin Created Scenario",
    "description": "A new scenario created through the admin API for a training course.",
    "category": "smishing",
    "difficulty": "intermediate",
    "fictional_context": "You work at Cedar Court, a fictional office complex.",
    "message_content": "URGENT: confirm your password and one-time code at https://example.com/now",
    "decision_prompt": "What should you do?",
    "recommended_action": "Verify through the official office portal and report the text.",
    "status": "draft",
    "options": [
        {"option_key": "A", "option_text": "Ignore the text and check in person.", "is_correct": True, "feedback": "Correct choice with a calm check."},
        {"option_key": "B", "option_text": "Send your password and code.", "is_correct": False, "feedback": "Unsafe."},
    ],
    "indicators": [
        {"indicator_text": "Urgency", "explanation": "Deadline pressure."},
        {"indicator_text": "Credential request", "explanation": "Asks for a password."},
    ],
}


def test_admin_create_publish_unpublish_archive(client, admin_headers, learner_headers, seeded):
    created = client.post("/api/v1/admin/scenarios", json=BASE, headers=admin_headers)
    assert created.status_code == 201
    sid = created.json()["id"]
    assert created.json()["status"] == "draft"
    assert client.get(f"/api/v1/scenarios/{sid}").status_code == 404

    published = client.post(f"/api/v1/admin/scenarios/{sid}/publish", headers=admin_headers)
    assert published.status_code == 200
    assert published.json()["status"] == "published"
    assert client.get(f"/api/v1/scenarios/{sid}").status_code == 200
    assert sid in [s["id"] for s in client.get("/api/v1/scenarios").json()["items"]]

    unpublished = client.post(f"/api/v1/admin/scenarios/{sid}/unpublish", headers=admin_headers)
    assert unpublished.json()["status"] == "draft"
    assert client.get(f"/api/v1/scenarios/{sid}").status_code == 404

    republished = client.post(f"/api/v1/admin/scenarios/{sid}/publish", headers=admin_headers)
    assert republished.json()["status"] == "published"
    archived = client.post(f"/api/v1/admin/scenarios/{sid}/archive", headers=admin_headers)
    assert archived.json()["status"] == "archived"
    assert client.get(f"/api/v1/scenarios/{sid}").status_code == 404


def test_admin_validation_rejects_bad_answer_key(client, admin_headers):
    bad = {**BASE, "options": [
        {"option_key": "A", "option_text": "Option one", "is_correct": False, "feedback": "No."},
        {"option_key": "B", "option_text": "Option two", "is_correct": False, "feedback": "No."},
    ]}
    res = client.post("/api/v1/admin/scenarios", json=bad, headers=admin_headers)
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"

    publish_direct = client.post("/api/v1/admin/scenarios", json={**BASE, "status": "published"}, headers=admin_headers)
    assert publish_direct.status_code == 422


def test_admin_analytics_and_users(client, admin_headers, learner_headers, seeded):
    overview = client.get("/api/v1/admin/overview", headers=admin_headers).json()
    assert overview["published_count"] == 14
    assert overview["learner_count"] == 1
    assert overview["total_attempts"] == 0

    scenario = seeded[0]
    from app.database import SessionLocal
    from app.models import ScenarioOption
    db = SessionLocal()
    try:
        opt_id = db.query(ScenarioOption).filter(
            ScenarioOption.scenario_id == scenario.id, ScenarioOption.is_correct.is_(True)
        ).first().id
    finally:
        db.close()
    assert client.post(
        f"/api/v1/scenarios/{scenario.id}/attempts", json={"option_id": opt_id}, headers=learner_headers
    ).status_code == 200

    analytics = client.get("/api/v1/admin/analytics?category=phishing", headers=admin_headers).json()
    assert analytics["by_scenario"][0]["scenario_id"] == scenario.id
    assert analytics["by_scenario"][0]["correct"] == 1
    assert analytics["by_category"][0]["accuracy"] == 100.0

    users = client.get("/api/v1/admin/users", headers=admin_headers).json()
    learner_row = next(u for u in users["items"] if u["email"] == "learner@example.com")
    assert learner_row["attempts"] == 1
    assert learner_row["correct"] == 1
