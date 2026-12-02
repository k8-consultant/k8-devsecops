import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200


def test_predict_normal(monkeypatch):
    monkeypatch.delenv("FAULT_INJECTION_ENABLED", raising=False)
    assert client.get("/predict").status_code == 200


def test_predict_fault_injection(monkeypatch):
    monkeypatch.setenv("FAULT_INJECTION_ENABLED", "true")
    assert client.get("/predict").status_code == 500
    assert client.get("/health").status_code == 200
    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    assert 'http_requests_total{handler="/predict",method="GET",status="5xx"}' in metrics.text
