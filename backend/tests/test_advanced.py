"""Advanced completion tests: hash lookup, text drift, queue, retrain, time spent."""

from __future__ import annotations

import hashlib
import io
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from app.config import settings
from app.seed_platform import seed_assessments, seed_platform_scenarios
from tests.test_platform import _malware_csv, _network_csv, _phishing_csv, _train, _upload


def _drifted_network_csv() -> bytes:
    lines = ["flow_duration,forward_packets,backward_packets,flow_bytes_per_second,flow_packets_per_second,label"]
    for i in range(10):
        lines.append(f"{5_000_000 + i},2,1,{45.0 + i},0.03,benign")
    return ("\n".join(lines) + "\n").encode()


def _wait_run(client, headers, run_id: str, timeout: float = 15.0) -> dict:
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        res = client.get(f"/api/v1/admin/models/runs/{run_id}", headers=headers)
        assert res.status_code == 200, res.text
        last = res.json()
        if last["status"] not in {"queued", "running"}:
            return last
        time.sleep(0.05)
    raise AssertionError(f"Training run {run_id} did not finish in time: {last}")


def test_hash_lookup_file_malware_and_validation(client, admin_headers, learner_headers, tmp_path, monkeypatch):
    sample = b"not-a-real-malware-sample-for-hash-test"
    digest = hashlib.sha256(sample).hexdigest()
    blocklist = tmp_path / "hashes.txt"
    blocklist.write_text(f"# test list\n{'a' * 64},OtherFamily\n{digest},TestTrojan\n", encoding="utf-8")
    monkeypatch.setattr(settings, "malware_hash_blocklist", str(blocklist))
    monkeypatch.setattr(settings, "hash_lookup_url", "")

    # Uploading bytes computes the SHA-256 in memory and finds a local match.
    res = client.post(
        "/api/v1/detect/hash",
        headers=learner_headers,
        files={"file": ("sample.bin", io.BytesIO(sample), "application/octet-stream")},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["sha256"] == digest
    assert body["size_bytes"] == len(sample)
    assert body["lookup"]["matched"] is True
    assert body["lookup"]["source"] == "local_blocklist"
    assert body["lookup"]["family"] == "TestTrojan"
    assert "does not store or execute" in body["disclaimer"].lower()
    assert body["detection_id"]

    # A miss is reported honestly.
    miss = client.post("/api/v1/detect/hash/lookup", headers=learner_headers, json={"sha256": "b" * 64})
    assert miss.status_code == 200
    assert miss.json()["lookup"]["matched"] is False
    assert "does not prove" in miss.json()["lookup"]["note"].lower()

    # Invalid hash format is rejected.
    bad = client.post("/api/v1/detect/hash/lookup", headers=learner_headers, json={"sha256": "xyz"})
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "INVALID_HASH"

    # Malware analysis accepts a hash, performs lookup and raises risk on a match.
    mal_ds = _upload(client, admin_headers, "malware_static", _malware_csv(), "mal.csv", name="Hash malware data").json()["id"]
    trained = _train(client, admin_headers, mal_ds, "malware_static", "random_forest")
    assert trained.status_code == 200, trained.text
    version = trained.json()["model_version"]
    client.post(f"/api/v1/admin/models/{version['id']}/approve", headers=admin_headers)
    client.post(f"/api/v1/admin/models/{version['id']}/activate", headers=admin_headers)
    analysed = client.post(
        "/api/v1/detect/malware",
        headers=learner_headers,
        json={
            "filename": "sample.bin",
            "sha256": digest.upper(),
            "features": {"file_size": 21000, "num_sections": 3, "entropy": 4.1, "imported_functions": 12},
        },
    )
    assert analysed.status_code == 200, analysed.text
    mbody = analysed.json()
    assert mbody["hash_lookup"]["matched"] is True
    assert mbody["risk_level"] == "high"
    assert mbody["sha256"] == digest
    assert any(ind.get("code") == "hash_lookup" for ind in mbody["indicators"])
    assert any("do not execute" in action.lower() for action in mbody["recommended_actions"])

    # No configured source is reported as unknown, not as safe.
    monkeypatch.setattr(settings, "malware_hash_blocklist", "")
    unconfigured = client.post("/api/v1/detect/hash/lookup", headers=learner_headers, json={"sha256": "c" * 64})
    assert unconfigured.status_code == 200
    lookup = unconfigured.json()["lookup"]
    assert lookup["matched"] is None
    assert "no hash reputation source is configured" in lookup["note"].lower()

    # A configured blocklist that does not exist is reported, not treated as a miss.
    monkeypatch.setattr(settings, "malware_hash_blocklist", str(tmp_path / "missing.txt"))
    missing = client.post("/api/v1/detect/hash/lookup", headers=learner_headers, json={"sha256": "c" * 64})
    assert missing.status_code == 200
    missing_lookup = missing.json()["lookup"]
    assert missing_lookup["matched"] is None
    assert "not found" in missing_lookup["note"].lower()

    # An explicit remote miss must stay a miss even when metadata is present.
    from app.hash_lookup import _parse_remote
    assert _parse_remote({"found": False, "data": {"signature": "Example"}})[0] is False
    assert _parse_remote({"query_status": "no_results", "data": [{"signature": "Example"}]})[0] is False
    assert _parse_remote({"data": [{"signature": "Example"}]}) == (True, "Example")


def test_text_model_detection_and_drift_monitoring(client, admin_headers, learner_headers):
    dataset = _upload(client, admin_headers, "phishing_text", _phishing_csv(), "text.csv", name="Text drift data").json()["id"]
    trained = _train(client, admin_headers, dataset, "phishing_text", "logistic_regression")
    assert trained.status_code == 200, trained.text
    version = trained.json()["model_version"]
    stats = version["feature_schema"]["text_stats"]
    assert stats["vocabulary_size"] > 0
    assert stats["mean_length"] > 0
    assert stats["positive_rate"] == 0.5
    client.post(f"/api/v1/admin/models/{version['id']}/approve", headers=admin_headers)
    client.post(f"/api/v1/admin/models/{version['id']}/activate", headers=admin_headers)

    normal = client.post(
        "/api/v1/detect/text",
        headers=learner_headers,
        json={
            "task": "phishing_text",
            "texts": [
                "Hi team, the project meeting moved to 4 PM in room 4, please review notes",
                "URGENT: verify your password and OTP at https://verify.example.com now or account closed",
            ],
        },
    )
    assert normal.status_code == 200, normal.text
    nbody = normal.json()
    assert nbody["texts_analysed"] == 2
    assert len(nbody["predictions"]) == 2
    assert nbody["detection_id"]
    assert "raw text is not saved" in nbody["disclaimer"].lower()

    shifted_text = "unseentokenalpha " * 200
    drifted = client.post(
        "/api/v1/detect/text",
        headers=learner_headers,
        json={"task": "phishing_text", "texts": [shifted_text] * 5},
    )
    assert drifted.status_code == 200, drifted.text
    dbody = drifted.json()
    assert dbody["drift_warnings"], dbody
    assert any("text drift" in w.lower() for w in dbody["drift_warnings"])
    assert dbody["input_stats"]["mean_length"] > 1000

    monitor = client.get(f"/api/v1/admin/models/{version['id']}/monitoring", headers=admin_headers).json()
    assert monitor["drift_events_total"] == 1
    assert monitor["recent_drift_warnings"]
    assert monitor["retrain_recommended"] is True
    assert "text drift check" in monitor["drift_monitoring"].lower()
    assert "drift warnings" in monitor["retraining_note"].lower()

    # Raw submitted text is not stored in detection history.
    history = client.get("/api/v1/detect/history/me", headers=learner_headers).json()
    assert "unseentokenalpha" not in json.dumps(history)

    # Empty text is rejected clearly.
    empty = client.post("/api/v1/detect/text", headers=learner_headers, json={"task": "phishing_text", "texts": ["  "]})
    assert empty.status_code == 422
    assert empty.json()["error"]["code"] == "EMPTY_TEXT"


def test_background_training_queue_retrain_and_auto_trigger(client, admin_headers, learner_headers, monkeypatch):
    dataset = _upload(client, admin_headers, "network_flow", _network_csv(), "flows.csv", name="Queued flows").json()["id"]

    queued = client.post(
        "/api/v1/admin/models/train",
        headers=admin_headers,
        json={"dataset_id": dataset, "task": "network_flow", "algorithm": "logistic_regression", "queue": True},
    )
    assert queued.status_code == 200, queued.text
    qbody = queued.json()
    assert qbody["model_version"] is None
    assert qbody["run"]["status"] in {"queued", "running", "completed"}
    run = _wait_run(client, admin_headers, qbody["run"]["id"])
    assert run["status"] == "completed", run
    assert run["model_version_id"]

    versions = client.get("/api/v1/admin/models/versions?task=network_flow", headers=admin_headers).json()["items"]
    v1 = next(v for v in versions if v["id"] == run["model_version_id"])
    assert v1["is_active"] is False and v1["approved"] is False
    client.post(f"/api/v1/admin/models/{v1['id']}/approve", headers=admin_headers)
    client.post(f"/api/v1/admin/models/{v1['id']}/activate", headers=admin_headers)

    # Opt-in automatic retraining queues when inference detects drift.
    monkeypatch.setattr(settings, "auto_retrain_on_drift", True)
    drifted = client.post(
        "/api/v1/detect/network",
        headers=learner_headers,
        files={"file": ("shifted.csv", io.BytesIO(_drifted_network_csv()), "text/csv")},
    )
    assert drifted.status_code == 200, drifted.text
    assert drifted.json()["validation_warnings"]
    audit = client.get("/api/v1/admin/audit-logs?page_size=50", headers=admin_headers).json()["items"]
    auto_rows = [row for row in audit if row["action"] == "auto_retrain_model"]
    assert auto_rows, audit[:5]
    auto_run = _wait_run(client, admin_headers, auto_rows[0]["detail"]["run_id"])
    assert auto_run["status"] == "completed", auto_run
    auto_versions = client.get("/api/v1/admin/models/versions?task=network_flow", headers=admin_headers).json()["items"]
    new_version = next(v for v in auto_versions if v["id"] == auto_run["model_version_id"])
    assert new_version["is_active"] is False and new_version["approved"] is False

    # A second drifted request must not queue another automatic retrain while
    # a newer version already exists for the task.
    before_auto = len(auto_rows)
    again = client.post(
        "/api/v1/detect/network",
        headers=learner_headers,
        files={"file": ("shifted2.csv", io.BytesIO(_drifted_network_csv()), "text/csv")},
    )
    assert again.status_code == 200, again.text
    audit2 = client.get("/api/v1/admin/audit-logs?page_size=50", headers=admin_headers).json()["items"]
    assert len([row for row in audit2 if row["action"] == "auto_retrain_model"]) == before_auto

    # Manual retrain queues another version from the same dataset and algorithm.
    retrain = client.post(f"/api/v1/admin/models/{v1['id']}/retrain", headers=admin_headers)
    assert retrain.status_code == 202, retrain.text
    retrain_body = retrain.json()
    assert retrain_body["status"] in {"queued", "running", "completed"}
    rrun = _wait_run(client, admin_headers, retrain_body["id"])
    assert rrun["status"] == "completed", rrun
    assert rrun["model_version_id"] and rrun["model_version_id"] != v1["id"]
    audit3 = client.get("/api/v1/admin/audit-logs?page_size=50", headers=admin_headers).json()["items"]
    assert any(row["action"] == "retrain_model" and row["target_id"] == v1["id"] for row in audit3)
    assert any(row["action"] == "complete_queued_training" for row in audit3)

    # Archived versions cannot be retrained.
    archived = client.post(f"/api/v1/admin/models/{new_version['id']}/archive", headers=admin_headers)
    assert archived.status_code == 200, archived.text
    rejected = client.post(f"/api/v1/admin/models/{new_version['id']}/retrain", headers=admin_headers)
    assert rejected.status_code == 409
    assert rejected.json()["error"]["code"] == "MODEL_ARCHIVED"


def test_concurrent_queued_and_sync_training_are_serialised(client, admin_headers, monkeypatch):
    import app.ml_training as ml_training

    dataset = _upload(client, admin_headers, "network_flow", _network_csv(), "flows.csv", name="Concurrent flows").json()["id"]
    payload = {
        "dataset_id": dataset,
        "task": "network_flow",
        "algorithm": "logistic_regression",
        "test_size": 0.2,
    }
    original = ml_training._execute_training
    state_lock = threading.Lock()
    state = {"active": 0, "max_active": 0, "calls": 0, "block_call": 1}
    started = threading.Event()
    release = threading.Event()

    def wrapped(*args, **kwargs):
        with state_lock:
            state["calls"] += 1
            call_no = state["calls"]
            state["active"] += 1
            state["max_active"] = max(state["max_active"], state["active"])
        try:
            if call_no == state["block_call"]:
                started.set()
                assert release.wait(10), "timed out waiting to release training"
            return original(*args, **kwargs)
        finally:
            with state_lock:
                state["active"] -= 1

    monkeypatch.setattr(ml_training, "_execute_training", wrapped)

    # A synchronous request is rejected while a queued run is executing.
    queued = client.post("/api/v1/admin/models/train", headers=admin_headers, json={**payload, "queue": True})
    assert queued.status_code == 200, queued.text
    queued_run_id = queued.json()["run"]["id"]
    assert started.wait(10), "queued training did not start"

    blocked_sync = client.post("/api/v1/admin/models/train", headers=admin_headers, json={**payload, "queue": False})
    assert blocked_sync.status_code == 409
    assert blocked_sync.json()["error"]["code"] == "TRAINING_IN_PROGRESS"
    duplicate_queue = client.post("/api/v1/admin/models/train", headers=admin_headers, json={**payload, "queue": True})
    assert duplicate_queue.status_code == 409
    assert duplicate_queue.json()["error"]["code"] == "TRAINING_IN_PROGRESS"

    release.set()
    finished = _wait_run(client, admin_headers, queued_run_id)
    assert finished["status"] == "completed", finished
    queued_version = finished["model_version_id"]
    assert queued_version

    # A queued request is rejected while a synchronous run is executing.
    with state_lock:
        state["block_call"] = state["calls"] + 1
    started.clear()
    release.clear()
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(
            client.post,
            "/api/v1/admin/models/train",
            headers=admin_headers,
            json={**payload, "queue": False},
        )
        assert started.wait(10), "synchronous training did not start"
        blocked_queue = client.post("/api/v1/admin/models/train", headers=admin_headers, json={**payload, "queue": True})
        assert blocked_queue.status_code == 409
        assert blocked_queue.json()["error"]["code"] == "TRAINING_IN_PROGRESS"
        release.set()
        sync_response = future.result(timeout=15)

    assert sync_response.status_code == 200, sync_response.text
    sync_version = sync_response.json()["model_version"]["id"]
    assert sync_version != queued_version
    assert state["max_active"] == 1
    versions = client.get(
        "/api/v1/admin/models/versions?task=network_flow&page_size=50", headers=admin_headers
    ).json()["items"]
    numbers = [v["version"] for v in versions]
    assert len(numbers) == len(set(numbers)) == 2


def test_time_spent_recommended_assessment_and_difficulty_filter(client, learner_headers, db_session, seeded):
    seed_platform_scenarios(db_session)
    seed_assessments(db_session)
    db_session.commit()

    beginners = client.get("/api/v1/assessments?difficulty=beginner", headers=learner_headers).json()["items"]
    assert beginners
    assert all(a["difficulty"] == "beginner" for a in beginners)
    easy_alias = client.get("/api/v1/assessments?difficulty=easy", headers=learner_headers).json()["items"]
    assert len(easy_alias) == len(beginners)

    initial = client.get("/api/v1/dashboard", headers=learner_headers).json()
    assert initial["total_time_spent_seconds"] == 0
    assert initial["recommended_assessment"] is not None
    assert initial["recommended_assessment"]["difficulty"] == "beginner"
    assert "current level is beginner" in initial["recommended_assessment"]["reason"].lower()

    from app.models import Assessment, AssessmentQuestion, Scenario, ScenarioOption

    scenario = (
        db_session.query(Scenario)
        .filter(Scenario.status == "published", Scenario.difficulty == "beginner")
        .first()
    )
    option = (
        db_session.query(ScenarioOption)
        .filter(ScenarioOption.scenario_id == scenario.id, ScenarioOption.is_correct.is_(True))
        .first()
    )
    attempt = client.post(
        f"/api/v1/scenarios/{scenario.id}/attempts",
        headers=learner_headers,
        json={"option_id": option.id, "duration_seconds": 42},
    )
    assert attempt.status_code == 200, attempt.text

    assessment = db_session.query(Assessment).filter(Assessment.difficulty == "beginner").first()
    questions = db_session.query(AssessmentQuestion).filter(AssessmentQuestion.assessment_id == assessment.id).all()
    answers = {q.id: q.correct_key for q in questions}
    submitted = client.post(
        f"/api/v1/assessments/{assessment.id}/attempts",
        headers=learner_headers,
        json={"answers": answers, "submission_key": "timed-attempt-1", "duration_seconds": 75},
    )
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()["duration_seconds"] == 75

    history = client.get("/api/v1/assessments/me/history", headers=learner_headers).json()["items"]
    assert history[0]["duration_seconds"] == 75

    dashboard = client.get("/api/v1/dashboard", headers=learner_headers).json()
    assert dashboard["total_time_spent_seconds"] == 117
    rec = dashboard["recommended_assessment"]
    assert rec is not None
    assert f"current level is {dashboard['adaptive_difficulty']}" in rec["reason"].lower()
    assert rec["difficulty"] in {"beginner", "intermediate", "advanced"}
