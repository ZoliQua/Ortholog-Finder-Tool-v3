"""Tests for API endpoints using FastAPI TestClient."""

import os
os.environ["OFT_DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["OFT_DEBUG"] = "false"


def test_health_check(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_list_organisms(client):
    response = client.get("/api/v1/organisms/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_list_presets(client):
    response = client.get("/api/v1/presets/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_organism_not_found(client):
    response = client.get("/api/v1/organisms/xx")
    assert response.status_code == 404


def test_get_preset_not_found(client):
    response = client.get("/api/v1/presets/nonexistent")
    assert response.status_code == 404


def test_list_snapshots(client):
    response = client.get("/api/v1/snapshots/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_snapshot_not_found(client):
    response = client.get("/api/v1/snapshots/999")
    assert response.status_code == 404


def test_get_snapshot_by_hash_not_found(client):
    response = client.get("/api/v1/snapshots/hash/abc123")
    assert response.status_code == 404


def test_analysis_validation_empty(client):
    response = client.post("/api/v1/analysis/run", json={})
    assert response.status_code == 422


def test_analysis_validation_too_few_organisms(client):
    response = client.post(
        "/api/v1/analysis/run",
        json={"organism_codes": ["sc"], "stringency": 2, "hit_threshold": 1},
    )
    assert response.status_code == 422
