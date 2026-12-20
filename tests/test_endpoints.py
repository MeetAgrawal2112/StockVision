from fastapi.testclient import TestClient
from main import app

client = TestClient(app, raise_server_exceptions=False)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "StockVision API"
    assert data["framework"] == "FastAPI"
    assert "/predict/" in data["endpoints"]


def test_metrics_endpoint():
    response = client.get("/metrics/")
    # If offline test predictions exist, returns 200 with metrics
    if response.status_code == 200:
        data = response.json()
        assert data["success"] is True
        assert data["available"] is True
        assert "metrics" in data
        assert "close" in data["metrics"]
    else:
        assert response.status_code == 503


def test_health_endpoint():
    response = client.get("/health/")
    assert response.status_code in (200, 503)
    data = response.json()
    assert "status" in data
    assert "model_loaded" in data
    assert "mongodb_connected" in data


def test_slash_and_no_slash_routing():
    # Both /health and /health/ should work without redirect issues
    res1 = client.get("/health")
    res2 = client.get("/health/")
    assert res1.status_code == res2.status_code

    res3 = client.get("/metrics")
    res4 = client.get("/metrics/")
    assert res3.status_code == res4.status_code
