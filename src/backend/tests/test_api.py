import os
import sys

# Ensure SQLite test DB so tests never require external Postgres
os.environ["DATABASE_URL"] = "sqlite:///./test_kyc_gaurd.db"
os.environ["APP_VERSION"] = "v1.0.0"

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from app.db import init_db
from app.main import app

init_db()
client = TestClient(app)


def test_health_endpoint():
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "KYC-GAURD API"
    assert "App Version:" in body["version"]


def test_metrics_endpoint():
    res = client.get("/metrics")
    assert res.status_code == 200
    assert "kyc_gaurd_http_requests_total" in res.text


def test_challenge_and_verify_genuine():
    chl = client.post("/api/v1/challenges")
    assert chl.status_code == 200
    challenge_id = chl.json()["challenge_id"]

    res = client.post(
        "/api/v1/verify",
        json={
            "challenge_id": challenge_id,
            "applicant_name": "Ayesha Khan",
            "scenario": "genuine",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["decision"] == "PASS"
    assert 0 <= body["risk_score"] <= 30
    assert len(body["artifact_tags"]) >= 1


def test_verify_face_swap_flagged_or_rejected():
    res = client.post(
        "/api/v1/verify",
        json={"applicant_name": "Test Spoof", "scenario": "face_swap"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["decision"] in ("FLAG", "REJECT")
    assert body["risk_score"] > 30


def test_audits_and_stats():
    audits = client.get("/api/v1/audits")
    assert audits.status_code == 200
    assert isinstance(audits.json(), list)
    assert len(audits.json()) >= 2

    stats = client.get("/api/v1/stats")
    assert stats.status_code == 200
    assert stats.json()["total_checks"] >= 2
