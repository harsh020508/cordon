"""Completion tests: model monitoring/drift, adaptive learning, deepfake report, admin filters."""

from __future__ import annotations

from app.seed_extra import seed_deepfake_cases
from app.seed_platform import seed_assessments, seed_platform_resources, seed_platform_scenarios
from tests.test_platform import _malware_csv, _network_csv, _phishing_csv, _train, _upload


def _drifted_network_csv() -> bytes:
    lines = ["flow_duration,forward_packets,backward_packets,flow_bytes_per_second,flow_packets_per_second,label"]
    for i in range(10):
        lines.append(f"{5_000_000 + i},2,1,{45.0 + i},0.03,benign")
    return ("\n".join(lines) + "\n").encode()


def test_model_monitoring_drift_and_previous_comparison(client, admin_headers, learner_headers):
    network_ds = _upload(client, admin_headers, "network_flow", _network_csv(), "flows.csv", name="Monitoring flows").json()["id"]
    trained = _train(client, admin_headers, network_ds, "network_flow", "logistic_regression")
    assert trained.status_code == 200, trained.text
    v1 = trained.json()["model_version"]
    client.post(f"/api/v1/admin/models/{v1['id']}/approve", headers=admin_headers)
    client.post(f"/api/v1/admin/models/{v1['id']}/activate", headers=admin_headers)

    empty_monitor = client.get(f"/api/v1/admin/models/{v1['id']}/monitoring", headers=admin_headers)
    assert empty_monitor.status_code == 200
    empty_body = empty_monitor.json()
    assert empty_body["predictions_total"] == 0
    assert empty_body["artifact_exists"] is True
    assert "no prediction history" in empty_body["retraining_note"].lower()
    assert "tabular" in empty_body["drift_monitoring"].lower()
    assert empty_body["previous_version"] is None

    # Shifted batch triggers a real data-drift warning from training range statistics.
    analysed = client.post(
        "/api/v1/detect/network",
        headers=learner_headers,
        files={"file": ("shifted.csv", _drifted_network_csv(), "text/csv")},
    )
    assert analysed.status_code == 200, analysed.text
    warnings = analysed.json()["validation_warnings"]
    assert any("data drift" in w.lower() for w in warnings), warnings

    monitor = client.get(f"/api/v1/admin/models/{v1['id']}/monitoring", headers=admin_headers).json()
    assert monitor["predictions_total"] == 1
    assert monitor["predictions_last_7_days"] == 1
    assert monitor["detections_by_severity"]
    assert monitor["recent_detections"][0]["category"] == "network_intrusion"
    assert monitor["last_prediction_at"] is not None

    # Second version exposes previous-version comparison.
    trained2 = _train(client, admin_headers, network_ds, "network_flow", "decision_tree")
    v2 = trained2.json()["model_version"]
    client.post(f"/api/v1/admin/models/{v2['id']}/approve", headers=admin_headers)
    client.post(f"/api/v1/admin/models/{v2['id']}/activate", headers=admin_headers)
    monitor2 = client.get(f"/api/v1/admin/models/{v2['id']}/monitoring", headers=admin_headers).json()
    assert monitor2["previous_version"]["version"] == 1
    assert monitor2["previous_version"]["accuracy"] is not None
    assert "accuracy_delta" in monitor2["previous_version"]
    assert monitor2["false_positive_rate"] is None

    # Dataset detail lists training runs and the models that used it.
    detail = client.get(f"/api/v1/admin/datasets/{network_ds}", headers=admin_headers).json()
    assert len(detail["used_by_runs"]) == 2
    assert v2["name"] in detail["used_by_model_names"]

    # Learners cannot read admin monitoring.
    assert client.get(f"/api/v1/admin/models/{v1['id']}/monitoring", headers=learner_headers).status_code == 403

    # Text models store length, vocabulary and positive-rate baselines for text drift checks.
    text_ds = _upload(client, admin_headers, "phishing_text", _phishing_csv(), "text.csv", name="Text data").json()["id"]
    text_v = _train(client, admin_headers, text_ds, "phishing_text", "logistic_regression").json()["model_version"]
    assert text_v["feature_schema"]["text_stats"]["vocabulary_size"] > 0
    client.post(f"/api/v1/admin/models/{text_v['id']}/approve", headers=admin_headers)
    client.post(f"/api/v1/admin/models/{text_v['id']}/activate", headers=admin_headers)
    text_monitor = client.get(f"/api/v1/admin/models/{text_v['id']}/monitoring", headers=admin_headers).json()
    assert "text drift check" in text_monitor["drift_monitoring"].lower()
    assert text_monitor["drift_events_total"] == 0

    # Out-of-distribution static features raise a caveat warning.
    mal_ds = _upload(client, admin_headers, "malware_static", _malware_csv(), "mal.csv", name="Malware data").json()["id"]
    mal_v = _train(client, admin_headers, mal_ds, "malware_static", "random_forest").json()["model_version"]
    client.post(f"/api/v1/admin/models/{mal_v['id']}/approve", headers=admin_headers)
    client.post(f"/api/v1/admin/models/{mal_v['id']}/activate", headers=admin_headers)
    ood = client.post(
        "/api/v1/detect/malware",
        headers=learner_headers,
        json={"filename": "weird.bin", "features": {"file_size": 810000, "num_sections": 7, "entropy": 15.0, "imported_functions": 140}},
    )
    assert ood.status_code == 200, ood.text
    assert any("out-of-distribution" in c.lower() for c in ood.json()["caveats"])
    mal_monitor = client.get(f"/api/v1/admin/models/{mal_v['id']}/monitoring", headers=admin_headers).json()
    assert mal_monitor["drift_events_total"] >= 1
    assert mal_monitor["recent_drift_warnings"]


def test_adaptive_dashboard_and_assessment_recommendations(client, learner_headers, db_session, seeded):
    seed_platform_scenarios(db_session)
    seed_assessments(db_session)
    db_session.commit()

    assessments = client.get("/api/v1/assessments", headers=learner_headers).json()["items"]
    network = next(a for a in assessments if a["domain"] == "network_security")
    detail = client.get(f"/api/v1/assessments/{network['id']}", headers=learner_headers).json()
    # Every answer key in the network assessment is A or B, so "C" is always wrong.
    failing = client.post(
        f"/api/v1/assessments/{network['id']}/attempts",
        headers=learner_headers,
        json={"answers": {q["id"]: "C" for q in detail["questions"]}, "submission_key": "fail-network-1"},
    )
    assert failing.status_code == 200
    assert failing.json()["score"] == 0

    recs = client.get("/api/v1/recommendations/me", headers=learner_headers).json()["items"]
    network_pick = next(r for r in recs if r["category"] == "network_security")
    assert "assessment average" in network_pick["reason"]
    assert "network security" in network_pick["reason"].lower()

    dashboard = client.get("/api/v1/dashboard", headers=learner_headers).json()
    assert dashboard["assessment_average_score"] == 0.0
    assert dashboard["assessment_attempts"] == 1
    assert dashboard["weak_domains"][0]["domain"] == "network_security"
    assert dashboard["adaptive_difficulty"] == "beginner"
    assert "0%" in dashboard["adaptive_reason"]
    assert any("assessment average" in s for s in dashboard["insights"]["suggestions"])

    # Two correct beginner scenario decisions raise the adaptive level to advanced.
    from app.models import Scenario, ScenarioOption

    picks = (
        db_session.query(Scenario)
        .filter(
            Scenario.status == "published",
            Scenario.difficulty == "beginner",
            Scenario.slug.in_(["the-suspicious-password-reset-link", "the-shared-admin-account"]),
        )
        .all()
    )
    assert len(picks) == 2
    for scenario in picks:
        option = db_session.query(ScenarioOption).filter(
            ScenarioOption.scenario_id == scenario.id, ScenarioOption.is_correct.is_(True)
        ).first()
        res = client.post(
            f"/api/v1/scenarios/{scenario.id}/attempts",
            headers=learner_headers,
            json={"option_id": option.id},
        )
        assert res.status_code == 200
        assert res.json()["is_correct"] is True

    advanced = client.get("/api/v1/dashboard", headers=learner_headers).json()
    assert advanced["adaptive_difficulty"] == "advanced"
    assert "100%" in advanced["adaptive_reason"]
    assert advanced["completed"] == 2


def test_deepfake_final_report(client, learner_headers, db_session):
    seed_deepfake_cases(db_session)
    db_session.commit()
    cases = client.get("/api/v1/deepfake?lang=en", headers=learner_headers).json()
    assert len(cases) == 10
    first = cases[0]
    detail = client.get(f"/api/v1/deepfake/{first['id']}?lang=en", headers=learner_headers).json()
    attempt = client.post(
        f"/api/v1/deepfake/{first['id']}/attempt",
        headers=learner_headers,
        json={
            "selected_key": "B",
            "language_code": "en",
            "verdict": "ai_generated",
            "trust_decision": "no",
            "selected_signs": detail["sign_choices"][:2],
        },
    )
    assert attempt.status_code == 200
    assert attempt.json()["is_correct"] is True

    report = client.get("/api/v1/deepfake/report/me", headers=learner_headers)
    assert report.status_code == 200
    body = report.json()
    assert body["total_cases"] == 10
    assert body["completed"] == 1
    assert body["average_score"] is not None
    assert body["strong_count"] + body["partial_count"] + body["needs_review_count"] == 1
    item = body["items"][0]
    assert item["case_id"] == first["id"]
    assert item["outcome"] in {"strong", "partial", "needs_review"}
    assert item["verdict"] == "ai_generated"
    assert item["trust_correct"] is True
    assert item["signs_matched"] == len(detail["sign_choices"][:2])
    assert item["signs_total"] >= 2
    assert item["recommended_action"]

    client.cookies.clear()
    assert client.get("/api/v1/deepfake/report/me").status_code == 401


def test_admin_filters_activity_analytics_and_platform_resources(client, admin_headers, learner_headers, db_session, seeded):
    seed_platform_scenarios(db_session)
    seed_assessments(db_session)
    created_resources = seed_platform_resources(db_session)
    db_session.commit()
    assert created_resources == 4
    resources = client.get("/api/v1/resources?category=Network security").json()["items"]
    assert len(resources) == 1
    assert resources[0]["slug"] == "network-security-fundamentals"

    # Admin action creates audit activity.
    dataset = _upload(client, admin_headers, "network_flow", _network_csv(), "flows.csv", name="Audit flows").json()
    trained = _train(client, admin_headers, dataset["id"], "network_flow", "logistic_regression")
    assert trained.status_code == 200

    # Learner completes one network scenario and fails the network assessment.
    from app.models import Assessment, AssessmentQuestion, Scenario, ScenarioOption

    network_scenario = db_session.query(Scenario).filter(Scenario.slug == "the-network-scan-alert").first()
    correct_option = db_session.query(ScenarioOption).filter(
        ScenarioOption.scenario_id == network_scenario.id, ScenarioOption.is_correct.is_(True)
    ).first()
    assert client.post(
        f"/api/v1/scenarios/{network_scenario.id}/attempts",
        headers=learner_headers,
        json={"option_id": correct_option.id},
    ).status_code == 200

    assessment = db_session.query(Assessment).filter(Assessment.domain == "network_security").first()
    qids = [q.id for q in db_session.query(AssessmentQuestion).filter(AssessmentQuestion.assessment_id == assessment.id).all()]
    assert client.post(
        f"/api/v1/assessments/{assessment.id}/attempts",
        headers=learner_headers,
        json={"answers": {qid: "C" for qid in qids}, "submission_key": "admin-view-fail"},
    ).status_code == 200

    overview = client.get("/api/v1/admin/overview", headers=admin_headers).json()
    assert overview["total_attempts"] >= 1
    assert overview["assessment_attempts"] >= 1
    assert any(row["domain"] == "network_security" for row in overview["weak_domains"])
    actions = {row["action"] for row in overview["recent_activity"]}
    assert "upload_dataset" in actions and "train_model" in actions
    assert all("created_at" in row for row in overview["recent_activity"])

    # Category filter narrows attempt counts to the chosen scenario domain.
    network_overview = client.get("/api/v1/admin/overview?category=network_security", headers=admin_headers).json()
    assert network_overview["total_attempts"] == 1
    assert network_overview["overall_accuracy"] == 100.0

    # Future date range yields empty attempt, detection and assessment sets.
    empty = client.get("/api/v1/admin/overview?date_from=2099-01-01", headers=admin_headers).json()
    assert empty["total_attempts"] == 0
    assert empty["detection_count"] == 0
    assert empty["assessment_attempts"] == 0

    analytics = client.get("/api/v1/admin/analytics", headers=admin_headers).json()
    assessment_row = next(row for row in analytics["assessment_by_domain"] if row["domain"] == "network_security")
    assert assessment_row["attempts"] == 1
    assert assessment_row["average_score"] == 0.0
    assert any(row["domain"] == "network_security" for row in analytics["weak_domains"])
