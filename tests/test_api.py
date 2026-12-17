"""Integration tests for FastAPI endpoints across all 8 machines."""

from fastapi.testclient import TestClient

from app import MACHINE_CATALOG, app

client = TestClient(app)


def test_health_and_static_assets():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["machines"] == 8

    idx = client.get("/")
    assert idx.status_code == 200
    assert "ModSim" in idx.text

    js_vendor = client.get("/static/vendor/plotly.min.js")
    assert js_vendor.status_code == 200
    assert len(js_vendor.content) > 100_000


def test_all_eight_machine_endpoints_default_payloads():
    r_list = client.get("/api/machines")
    assert r_list.status_code == 200
    assert len(r_list.json()["machines"]) == 8

    for item in MACHINE_CATALOG:
        mid = item["id"]
        resp = client.post(f"/api/simulate/{mid}", json={})
        assert resp.status_code == 200, f"{mid} failed: {resp.text}"
        data = resp.json()
        assert data["machine"] == mid
        assert "metrics" in data and len(data["metrics"]) >= 5
        assert "series" in data
        assert "table" in data and len(data["table"]) > 0


def test_validation_error_returns_422():
    resp = client.post("/api/simulate/jaw_crusher", json={"oss_mm": 90.0, "css_mm": 120.0})
    assert resp.status_code == 422
    assert "CSS" in resp.json()["detail"]

    unknown = client.post("/api/simulate/nonexistent", json={})
    assert unknown.status_code == 404
