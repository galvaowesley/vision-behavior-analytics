"""API smoke tests that do not require the model files."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "models_ready" in body


def test_features_catalog():
    response = client.get("/api/features")
    assert response.status_code == 200
    features = response.json()
    ids = {f["id"] for f in features}
    assert {"face_mesh", "gaze", "drowsiness", "recognition", "attention"} <= ids
    # attention depends on gaze and the face mesh
    attention = next(f for f in features if f["id"] == "attention")
    assert "gaze" in attention["depends_on"]
