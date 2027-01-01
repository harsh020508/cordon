"""ML analysis API, heuristics, privacy and missing-artifact handling."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.ml_service import MLService, ml_service


PHISHING_TEXT = (
    "URGENT: your account will be suspended in 30 minutes. Confirm your password and one-time code "
    "at https://example.com/verify now. Do not tell anyone."
)
LEGIT_TEXT = (
    "Hi Sam, the team lunch is booked for Thursday at 12:30 in the cedar room. "
    "Let me know if you have any dietary requirements before Tuesday."
)


def test_analysis_returns_model_and_separate_indicators(client, learner_headers):
    res = client.post(
        "/api/v1/analysis",
        json={"message_body": PHISHING_TEXT, "subject": "Action required", "sender_display": "security@alerts.example.com"},
        headers=learner_headers,
    )
    assert res.status_code == 200
    body = res.json()
    assert body["classification"] == "likely_phishing"
    assert body["model_label"] == "phishing"
    assert 0.0 <= body["model_score"] <= 1.0
    assert "not a calibrated probability" in body["score_note"]
    assert len(body["indicators"]) >= 2
    assert body["recommended_actions"]
    assert "Educational estimate only" in body["disclaimer"]
    assert body["saved_history_id"] is None


def test_legitimate_text_and_opt_in_history(client, learner_headers):
    res = client.post("/api/v1/analysis", json={"message_body": LEGIT_TEXT}, headers=learner_headers)
    assert res.status_code == 200
    assert res.json()["indicators"] == []
    assert "not proof of safety" in res.json()["explanation"]

    saved = client.post(
        "/api/v1/analysis", json={"message_body": PHISHING_TEXT, "save_to_history": True}, headers=learner_headers
    )
    assert saved.status_code == 200
    history_id = saved.json()["saved_history_id"]
    assert history_id

    history = client.get("/api/v1/analysis/me", headers=learner_headers).json()
    assert history["total"] == 1
    item = history["items"][0]
    assert item["id"] == history_id
    assert "message_body" not in item
    assert client.delete(f"/api/v1/analysis/me/{history_id}", headers=learner_headers).status_code == 204
    assert client.get("/api/v1/analysis/me", headers=learner_headers).json()["total"] == 0


def test_analysis_input_validation(client, learner_headers):
    assert client.post("/api/v1/analysis", json={"message_body": "   "}, headers=learner_headers).status_code == 422
    assert client.post("/api/v1/analysis", json={"message_body": "hello"}, headers=learner_headers).status_code == 422
    assert client.post("/api/v1/analysis", json={"message_body": "x" * 10001}, headers=learner_headers).status_code == 422
    client.cookies.clear()
    assert client.post("/api/v1/analysis", json={"message_body": LEGIT_TEXT}).status_code == 401


def test_missing_model_artifact_produces_safe_error(client, learner_headers, tmp_path: Path):
    original = ml_service.artifact_path
    try:
        ml_service.artifact_path = tmp_path / "missing_model.joblib"
        ml_service.load()
        assert ml_service.available is False
        res = client.post("/api/v1/analysis", json={"message_body": PHISHING_TEXT}, headers=learner_headers)
        assert res.status_code == 503
        assert res.json()["error"]["code"] == "MODEL_UNAVAILABLE"
    finally:
        ml_service.artifact_path = original
        ml_service.load()


def test_standalone_service_load(tmp_path: Path):
    svc = MLService(tmp_path / "not_here.joblib")
    svc.load()
    assert svc.available is False
    assert "missing" in svc.error.lower()
