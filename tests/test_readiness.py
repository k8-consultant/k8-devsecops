from unittest.mock import patch

from fastapi.testclient import TestClient
from psycopg_pool import PoolTimeout

from main import app


@patch("main.create_connection_pool")
def test_readiness_database_disabled(mock_create_pool, monkeypatch):
    monkeypatch.setenv("DB_ENABLED", "false")
    with TestClient(app) as client:
        response = client.get("/ready")
        assert response.status_code == 200
        assert response.json()["database"] == "disabled"
    mock_create_pool.assert_not_called()


@patch("main.check_database")
@patch("main.create_connection_pool")
def test_readiness_database_connected(mock_create_pool, mock_check, monkeypatch):
    monkeypatch.setenv("DB_ENABLED", "true")
    mock_check.return_value = True
    pool = mock_create_pool.return_value

    with TestClient(app) as client:
        response = client.get("/ready")
        assert response.status_code == 200
        assert response.json()["database"] == "connected"
        pool.open.assert_called_once_with(wait=False)
        mock_check.assert_called_once_with(pool)

    pool.close.assert_called_once()


@patch("main.check_database")
@patch("main.create_connection_pool")
def test_readiness_database_unavailable(mock_create_pool, mock_check, monkeypatch):
    monkeypatch.setenv("DB_ENABLED", "true")
    mock_check.side_effect = PoolTimeout("Database unavailable")

    with TestClient(app) as client:
        response = client.get("/ready")
        assert response.status_code == 503
        assert response.json() == {"detail": "Database unavailable"}
        assert client.get("/health").status_code == 200
