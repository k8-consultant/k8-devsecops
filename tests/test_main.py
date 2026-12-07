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


def test_runtime_fault_marker(monkeypatch, tmp_path):
    marker = tmp_path / "runtime-fault"
    monkeypatch.setattr("main.RUNTIME_FAULT_MARKER", marker)
    monkeypatch.setenv("FAULT_INJECTION_ENABLED", "false")
    monkeypatch.setenv("RUNTIME_FAULT_ENABLED", "true")
    assert client.get("/predict").status_code == 200
    marker.touch()
    assert client.get("/predict").status_code == 500
    assert client.get("/health").status_code == 200
    marker.unlink()
    assert client.get("/predict").status_code == 200


def test_runtime_fault_disabled(monkeypatch, tmp_path):
    marker = tmp_path / "runtime-fault"
    marker.touch()
    monkeypatch.setattr("main.RUNTIME_FAULT_MARKER", marker)
    monkeypatch.setenv("FAULT_INJECTION_ENABLED", "false")
    monkeypatch.delenv("RUNTIME_FAULT_ENABLED", raising=False)
    assert client.get("/predict").status_code == 200
