"""Platform upgrade tests: datasets, ML lifecycle, detection, threats, assessments, modules."""

from __future__ import annotations

import io
import time

from app.seed_platform import seed_assessments, seed_platform_scenarios


def _network_csv(rows_per_class: int = 30) -> bytes:
    lines = ["flow_duration,forward_packets,backward_packets,flow_bytes_per_second,flow_packets_per_second,label"]
    for i in range(rows_per_class):
        lines.append(f"{100 + i},2,1,{40.0 + i},0.02,benign")
    for i in range(rows_per_class):
        lines.append(f"{900000 + i},40000,0,{550000.0 + i},4200.0,DDoS")
    return ("\n".join(lines) + "\n").encode()


def _malware_csv(rows_per_class: int = 30) -> bytes:
    lines = ["file_size,num_sections,entropy,imported_functions,label"]
    for i in range(rows_per_class):
        lines.append(f"{20000 + i},3,4.1,12,benign")
    for i in range(rows_per_class):
        lines.append(f"{810000 + i},7,7.8,140,malware")
    return ("\n".join(lines) + "\n").encode()


def _phishing_csv(rows_per_class: int = 30) -> bytes:
    lines = ["text,label"]
    for i in range(rows_per_class):
        lines.append(f'"Hi team, the project meeting moved to {i + 1} PM in room 4, please review notes",legitimate')
    for i in range(rows_per_class):
        lines.append(f'"URGENT: verify your password and OTP at https://verify-{i}.example.com now or account closed",phishing')
    return ("\n".join(lines) + "\n").encode()


def _upload(client, headers, task, content, filename, name="Test dataset"):
    return client.post(
        "/api/v1/admin/datasets",
        headers=headers,
        data={"task": task, "name": name},
        files={"file": (filename, io.BytesIO(content), "application/octet-stream")},
    )


def _train(client, headers, dataset_id, task, algorithm):
    return client.post(
        "/api/v1/admin/models/train",
        headers=headers,
        json={"dataset_id": dataset_id, "task": task, "algorithm": algorithm},
    )


def test_dataset_permissions_validation_and_preview(client, admin_headers, learner_headers):
    res = client.get("/api/v1/admin/datasets/schemas", headers=admin_headers)
    assert res.status_code == 200
    tasks = {p["task"] for p in res.json()["items"]}
    assert {"phishing_text", "malicious_url", "network_flow", "malware_static"} <= tasks

    # Learners cannot reach admin dataset endpoints.
    denied = _upload(client, learner_headers, "network_flow", _network_csv(), "flows.csv")
    assert denied.status_code == 403

    # Unsupported extension is rejected.
    bad_ext = _upload(client, admin_headers, "network_flow", b"hello", "flows.txt")
    assert bad_ext.status_code == 422
    assert bad_ext.json()["error"]["code"] == "UNSUPPORTED_FORMAT"

    # Valid dataset upload.
    ok = _upload(client, admin_headers, "network_flow", _network_csv(), "flows.csv", name="Flows sample")
    assert ok.status_code == 201
    body = ok.json()
    assert body["status"] == "validated"
    assert body["row_count"] == 60
    assert body["validation"]["label_column"] == "label"
    assert body["validation"]["classes"] == {"benign": 30, "DDoS": 30}
    assert len(body["preview"]) == 8

    preview = client.get(f"/api/v1/admin/datasets/{body['id']}/preview?limit=3", headers=admin_headers).json()
    assert len(preview["rows"]) == 3

    # Missing label column is stored as invalid with clear errors.
    invalid_csv = b"flow_duration,forward_packets\n1,2\n3,4\n"
    invalid = _upload(client, admin_headers, "network_flow", invalid_csv, "broken.csv", name="Broken")
    assert invalid.status_code == 201
    assert invalid.json()["status"] == "invalid"
    assert invalid.json()["validation"]["errors"]

    # Task mismatch is rejected before training and invalid dataset cannot train.
    mismatch = _train(client, admin_headers, body["id"], "malware_static", "logistic_regression")
    assert mismatch.status_code == 422
    assert mismatch.json()["error"]["code"] == "TASK_MISMATCH"

    invalid_id = invalid.json()["id"]
    invalid_train = _train(client, admin_headers, invalid_id, "network_flow", "logistic_regression")
    assert invalid_train.status_code == 422
    assert invalid_train.json()["error"]["code"] == "DATASET_INVALID"

    # Unused dataset can be archived, then deleted.
    archived = client.post(f"/api/v1/admin/datasets/{invalid_id}/archive", headers=admin_headers)
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"
    deleted = client.delete(f"/api/v1/admin/datasets/{invalid_id}", headers=admin_headers)
    assert deleted.status_code == 204


def test_network_model_lifecycle_and_detection(client, admin_headers, learner_headers):
    upload = _upload(client, admin_headers, "network_flow", _network_csv(), "flows.csv", name="Flow training")
    dataset_id = upload.json()["id"]

    # No active model yet -> honest 503.
    before = client.post(
        "/api/v1/detect/network",
        headers=learner_headers,
        files={"file": ("flows.csv", io.BytesIO(_network_csv(5)), "text/csv")},
    )
    assert before.status_code == 503
    assert before.json()["error"]["code"] == "MODEL_UNAVAILABLE"

    trained = _train(client, admin_headers, dataset_id, "network_flow", "logistic_regression")
    assert trained.status_code == 200, trained.text
    run = trained.json()["run"]
    version = trained.json()["model_version"]
    assert run["status"] == "completed"
    assert version["is_active"] is False
    assert version["approved"] is False
    metrics = version["metrics"]
    assert metrics["accuracy"] >= 0.8
    assert "confusion_matrix" in metrics
    assert metrics["train_rows"] > 0 and metrics["test_rows"] > 0

    # Training again creates a new version, still inactive.
    trained_v2 = _train(client, admin_headers, dataset_id, "network_flow", "decision_tree")
    assert trained_v2.status_code == 200
    v2 = trained_v2.json()["model_version"]
    assert v2["version"] == 2

    # Activation requires approval.
    needs_approval = client.post(f"/api/v1/admin/models/{version['id']}/activate", headers=admin_headers)
    assert needs_approval.status_code == 409
    assert needs_approval.json()["error"]["code"] == "APPROVAL_REQUIRED"

    assert client.post(f"/api/v1/admin/models/{version['id']}/approve", headers=admin_headers).status_code == 200
    activated = client.post(f"/api/v1/admin/models/{version['id']}/activate", headers=admin_headers)
    assert activated.status_code == 200
    assert activated.json()["is_active"] is True

    # Dataset in use cannot be deleted.
    in_use = client.delete(f"/api/v1/admin/datasets/{dataset_id}", headers=admin_headers)
    assert in_use.status_code == 409

    analysis = client.post(
        "/api/v1/detect/network",
        headers=learner_headers,
        files={"file": ("flows.csv", io.BytesIO(_network_csv(5)), "text/csv")},
    )
    assert analysis.status_code == 200, analysis.text
    result = analysis.json()
    assert result["rows_analysed"] == 10
    assert result["flagged_count"] == 5
    assert result["benign_count"] == 5
    assert "Distributed denial of service (DDoS)" in result["detected_patterns"]
    assert result["severity"] in {"low", "medium", "high"}
    assert result["detection_id"]
    assert "not live packet capture" in result["disclaimer"].lower()

    # Missing feature columns -> clear 422.
    bad = client.post(
        "/api/v1/detect/network",
        headers=learner_headers,
        files={"file": ("bad.csv", io.BytesIO(b"foo,bar\n1,2\n"), "text/csv")},
    )
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "MISSING_FEATURES"

    # Promote v2 then roll back to older v1.
    client.post(f"/api/v1/admin/models/{v2['id']}/approve", headers=admin_headers)
    assert client.post(f"/api/v1/admin/models/{v2['id']}/activate", headers=admin_headers).json()["is_active"] is True
    rollback = client.post(f"/api/v1/admin/models/{version['id']}/rollback", headers=admin_headers)
    assert rollback.status_code == 200
    assert rollback.json()["is_active"] is True
    versions = client.get("/api/v1/admin/models/versions?task=network_flow", headers=admin_headers).json()["items"]
    active = [v for v in versions if v["is_active"]]
    assert len(active) == 1 and active[0]["id"] == version["id"]

    # Public catalog exposes the active version.
    catalog = client.get("/api/v1/models/catalog").json()
    assert any(item["task"] == "network_flow" for item in catalog["items"])

    # Audit trail recorded the lifecycle.
    audit = client.get("/api/v1/admin/audit-logs?page_size=50", headers=admin_headers).json()["items"]
    actions = {row["action"] for row in audit}
    assert {"upload_dataset", "train_model", "approve_model", "activate_model", "rollback_model"} <= actions
    assert all(row["detail"] for row in audit)


def test_bundled_models_enable_all_detectors(client, admin_headers, learner_headers, db_session):
    from app.ml_training import ensure_bundled_models

    assert ensure_bundled_models(db_session) == 4
    assert ensure_bundled_models(db_session) == 0

    catalog = client.get("/api/v1/models/catalog").json()
    by_task = {item["task"]: item for item in catalog["items"]}
    assert {"phishing_text", "malicious_url", "network_flow", "malware_static"} <= set(by_task)
    assert by_task["phishing_text"]["name"] == "phishing_text-logistic_regression-v1"
    for task in ("phishing_text", "malicious_url", "network_flow", "malware_static"):
        assert by_task[task]["metrics"]["accuracy"] >= 0.7

    # Bundled datasets are registered as normal validated datasets.
    datasets = client.get("/api/v1/admin/datasets?page_size=50", headers=admin_headers).json()
    assert datasets["total"] == 4
    rows_by_task = {row["task"]: row for row in datasets["items"]}
    assert set(rows_by_task) == {"phishing_text", "malicious_url", "network_flow", "malware_static"}
    assert all(row["status"] == "validated" for row in rows_by_task.values())
    assert rows_by_task["network_flow"]["row_count"] == 148517

    result = client.post(
        "/api/v1/detect/text",
        headers=learner_headers,
        json={
            "task": "phishing_text",
            "texts": [
                "URGENT: verify your password and OTP at https://verify.example.com now or account closed",
                "Hi team, the project meeting moved to 4 PM in room 4",
            ],
        },
    )
    assert result.status_code == 200, result.text
    body = result.json()
    assert body["texts_analysed"] == 2
    assert set(body["label_counts"]) <= {"legitimate", "phishing"}
    assert body["flagged_count"] >= 1

    # URL text detection uses the bundled malicious_url model.
    url_result = client.post(
        "/api/v1/detect/text",
        headers=learner_headers,
        json={
            "task": "malicious_url",
            "texts": [
                "https://www.example.org/docs/guide",
                "http://login-secure-account.example.net/verify",
            ],
        },
    )
    assert url_result.status_code == 200, url_result.text
    url_body = url_result.json()
    assert url_body["texts_analysed"] == 2
    assert set(url_body["label_counts"]) <= {"benign", "malicious"}

    # Network-flow detection accepts CSV rows with the schema feature columns.
    network_schema = by_task["network_flow"]["feature_schema"]
    network_features = network_schema["feature_columns"]
    assert len(network_features) == 38
    stats = network_schema.get("training_stats") or {}
    network_row = ",".join(str((stats.get(f) or {}).get("mean", 0)) for f in network_features)
    network_csv = (",".join(network_features) + "\n" + network_row + "\n" + network_row + "\n").encode()
    network = client.post(
        "/api/v1/detect/network",
        headers=learner_headers,
        files={"file": ("flows.csv", io.BytesIO(network_csv), "text/csv")},
    )
    assert network.status_code == 200, network.text
    assert network.json()["rows_analysed"] == 2

    # Static malware detection accepts numeric values from the schema.
    malware_schema = by_task["malware_static"]["feature_schema"]
    malware_features = malware_schema["feature_columns"]
    assert len(malware_features) >= 2
    malware_stats = malware_schema.get("training_stats") or {}
    malware_values = {
        name: (malware_stats.get(name) or {}).get("mean", 0) for name in malware_features
    }
    malware = client.post(
        "/api/v1/detect/malware",
        headers=learner_headers,
        json={"filename": "sample.exe", "features": malware_values},
    )
    assert malware.status_code == 200, malware.text
    assert malware.json()["label"] in {"benign", "malware"}

    # Bundled versions link to bundled real datasets, so in-app retraining works
    # without an admin upload. The new version stays inactive until approved.
    retrain = client.post(
        f"/api/v1/admin/models/{by_task['malware_static']['id']}/retrain", headers=admin_headers
    )
    assert retrain.status_code == 202, retrain.text
    run_id = retrain.json()["id"]
    run = {}
    for _ in range(200):
        run = client.get(f"/api/v1/admin/models/runs/{run_id}", headers=admin_headers).json()
        if run["status"] in {"completed", "failed"}:
            break
        time.sleep(0.1)
    assert run["status"] == "completed", run
    versions = client.get(
        "/api/v1/admin/models/versions?task=malware_static&page_size=50", headers=admin_headers
    ).json()["items"]
    assert len(versions) == 2
    assert any(v["version"] == 2 and not v["is_active"] for v in versions)


def test_malware_and_phishing_text_training_and_detection(client, admin_headers, learner_headers):
    mal_upload = _upload(client, admin_headers, "malware_static", _malware_csv(), "malware.csv", name="Static features")
    mal_ds = mal_upload.json()["id"]
    trained = _train(client, admin_headers, mal_ds, "malware_static", "random_forest")
    assert trained.status_code == 200, trained.text
    mv = trained.json()["model_version"]
    client.post(f"/api/v1/admin/models/{mv['id']}/approve", headers=admin_headers)
    client.post(f"/api/v1/admin/models/{mv['id']}/activate", headers=admin_headers)

    suspicious = client.post(
        "/api/v1/detect/malware",
        headers=learner_headers,
        json={
            "filename": "invoice.exe",
            "file_size_bytes": 812000,
            "sha256": "a" * 64,
            "features": {"file_size": 810000, "num_sections": 7, "entropy": 7.8, "imported_functions": 140},
        },
    )
    assert suspicious.status_code == 200, suspicious.text
    body = suspicious.json()
    assert body["label"] == "malware"
    assert body["risk_level"] == "high"
    assert body["detection_id"]
    assert "never executes" in body["disclaimer"].lower()

    benign = client.post(
        "/api/v1/detect/malware",
        headers=learner_headers,
        json={"filename": "notes.pdf", "features": {"file_size": 21000, "num_sections": 3, "entropy": 4.1, "imported_functions": 12}},
    )
    assert benign.status_code == 200
    assert benign.json()["risk_level"] == "low"

    empty = client.post("/api/v1/detect/malware", headers=learner_headers, json={"features": {"unknown": 1}})
    assert empty.status_code == 422
    assert empty.json()["error"]["code"] == "INVALID_FEATURES"

    history = client.get("/api/v1/detect/history/me", headers=learner_headers).json()
    assert history["total"] == 2

    # Phishing text task trains and reports positive-class metrics.
    phish_upload = _upload(client, admin_headers, "phishing_text", _phishing_csv(), "phish.csv", name="Message text")
    assert phish_upload.status_code == 201, phish_upload.text
    phish_ds = phish_upload.json()["id"]
    phish_train = _train(client, admin_headers, phish_ds, "phishing_text", "logistic_regression")
    assert phish_train.status_code == 200, phish_train.text
    pm = phish_train.json()["model_version"]["metrics"]
    assert pm["accuracy"] >= 0.8
    assert pm["positive_label"] == "phishing"
    assert pm["precision_positive"] is not None
    assert pm["roc_auc"] is not None

    # Learners cannot manage models.
    denied = client.post(f"/api/v1/admin/models/{mv['id']}/deactivate", headers=learner_headers)
    assert denied.status_code == 403


def test_assessments_grading_history_and_duplicates(client, learner_headers, db_session):
    seed_assessments(db_session)
    db_session.commit()

    listing = client.get("/api/v1/assessments", headers=learner_headers).json()["items"]
    assert len(listing) == 7
    domains = {a["domain"] for a in listing}
    assert {"phishing_social", "network_security", "malware_awareness", "web_security", "iot_security", "identity_access", "password_security"} <= domains

    network = next(a for a in listing if a["domain"] == "network_security")
    detail = client.get(f"/api/v1/assessments/{network['id']}", headers=learner_headers).json()
    assert len(detail["questions"]) == 5
    for q in detail["questions"]:
        assert all("correct_key" not in o for o in q["options"])
        assert "explanation" not in q

    # Submit a perfect attempt using keys from the database answer key.
    from app.models import Assessment, AssessmentQuestion
    row = db_session.get(Assessment, network["id"])
    answers = {q.id: q.correct_key for q in db_session.query(AssessmentQuestion).filter(AssessmentQuestion.assessment_id == row.id).all()}
    first = client.post(
        f"/api/v1/assessments/{network['id']}/attempts",
        headers=learner_headers,
        json={"answers": answers, "submission_key": "attempt-key-1"},
    )
    assert first.status_code == 200, first.text
    result = first.json()
    assert result["score"] == 100
    assert result["correct_count"] == 5
    assert result["duplicate"] is False
    assert result["xp_earned"] == 40
    assert all(r["is_correct"] and r["explanation"] for r in result["results"])

    # Same submission key returns the stored attempt without duplicate XP.
    retry = client.post(
        f"/api/v1/assessments/{network['id']}/attempts",
        headers=learner_headers,
        json={"answers": answers, "submission_key": "attempt-key-1"},
    )
    assert retry.status_code == 200
    assert retry.json()["duplicate"] is True
    assert retry.json()["xp_earned"] == result["xp_earned"]

    # Retake with wrong answers is allowed and graded lower.
    partial = client.post(
        f"/api/v1/assessments/{network['id']}/attempts",
        headers=learner_headers,
        json={"answers": {next(iter(answers)): "A"}, "submission_key": "attempt-key-2"},
    )
    assert partial.status_code == 200
    assert partial.json()["duplicate"] is False
    assert partial.json()["score"] <= 20

    unknown_question = client.post(
        f"/api/v1/assessments/{network['id']}/attempts",
        headers=learner_headers,
        json={"answers": {"not-a-real-question": "A"}},
    )
    assert unknown_question.status_code == 422

    history = client.get("/api/v1/assessments/me/history", headers=learner_headers).json()
    assert history["total"] == 2
    progress = client.get("/api/v1/assessments/me/progress", headers=learner_headers).json()
    assert progress["total_attempts"] == 2
    assert progress["by_domain"][0]["domain"] == "network_security"


def test_threat_intelligence_workspace(client, admin_headers, learner_headers):
    # Analysis creates a metadata-only phishing finding.
    analysed = client.post(
        "/api/v1/analysis",
        headers=learner_headers,
        json={"message_body": "URGENT: confirm your password and OTP at https://verify.example.com now. Do not tell anyone."},
    )
    assert analysed.status_code == 200

    denied = client.get("/api/v1/admin/threats", headers=learner_headers)
    assert denied.status_code == 403

    listing = client.get("/api/v1/admin/threats", headers=admin_headers).json()
    assert listing["total"] >= 1
    finding = listing["items"][0]
    assert finding["category"] == "phishing"
    assert finding["source"] == "analyser"
    # Message text must not be stored in the finding details.
    assert "URGENT" not in str(finding["details"])

    summary = client.get("/api/v1/admin/threats/summary", headers=admin_headers).json()
    assert summary["total"] >= 1
    assert summary["by_category"].get("phishing", 0) >= 1

    marked = client.patch(
        f"/api/v1/admin/threats/{finding['id']}",
        headers=admin_headers,
        json={"status": "false_positive"},
    )
    assert marked.status_code == 200
    assert marked.json()["status"] == "false_positive"

    audit = client.get("/api/v1/admin/audit-logs?action=review_detection", headers=admin_headers).json()
    assert audit["total"] == 1
    assert audit["items"][0]["detail"]["to"] == "false_positive"


def test_education_modules_and_platform_scenarios(client, db_session):
    modules = client.get("/api/v1/modules").json()["items"]
    assert {m["domain"] for m in modules} == {"web_security", "iot_security"}

    web = client.get("/api/v1/modules/web_security").json()
    assert len(web["lessons"]) == 6
    slugs = {lesson["slug"] for lesson in web["lessons"]}
    assert {"sql-injection", "cross-site-scripting-xss", "broken-authentication", "broken-access-control", "security-misconfiguration", "insecure-file-upload"} <= slugs
    iot = client.get("/api/v1/modules/iot_security").json()
    assert len(iot["lessons"]) == 5
    assert "does not inspect" in iot["safety_scope"].lower()
    assert client.get("/api/v1/modules/unknown").status_code == 404

    created = seed_platform_scenarios(db_session)
    db_session.commit()
    assert created == 12

    from app.models import Scenario
    rows = db_session.query(Scenario).filter(Scenario.status == "published").all()
    new_rows = [s for s in rows if s.category in {"network_security", "malware_awareness", "web_security", "iot_security", "identity_access", "password_security"}]
    assert len(new_rows) == 12
    for scenario in new_rows:
        correct = [o for o in scenario.options if o.is_correct]
        assert len(correct) == 1, scenario.slug
        assert len(scenario.options) >= 3
        assert len(scenario.indicators) >= 3


def test_admin_overview_includes_platform_health(client, admin_headers, learner_headers):
    overview = client.get("/api/v1/admin/overview", headers=admin_headers).json()
    for key in (
        "datasets_count", "validated_datasets", "model_versions_count", "active_models",
        "training_runs_count", "detection_count", "detections_by_category", "detections_by_severity",
        "assessments_count", "assessment_attempts", "simulation_completion_rate", "active_model_rows",
    ):
        assert key in overview
    assert overview["datasets_count"] == 0
    assert overview["active_models"] == 0
