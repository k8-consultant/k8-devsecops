
from unittest.mock import patch

from database import create_connection_pool, check_database


@patch("database.ConnectionPool")
@patch("database.get_database_credentials")
def test_create_connection_pool(
    mock_credentials,
    mock_pool,
    monkeypatch
):

    monkeypatch.setenv(
        "DB_SSL_ROOT_CERT",
        "/app/certs/global-bundle.pem"
    )

    mock_credentials.return_value = {
        "host": "test.database.local",
        "port": 5432,
        "dbname": "devsecops",
        "username": "fastapi_user",
        "password": "mock-password"
    }

    create_connection_pool()

    mock_credentials.assert_called_once()

    arguments = mock_pool.call_args.kwargs

    assert arguments["min_size"] == 1
    assert arguments["max_size"] == 5
    assert arguments["open"] is False

    assert arguments["kwargs"]["sslmode"] == "verify-full"
    assert arguments["kwargs"]["user"] == "fastapi_user"


@patch("database.ConnectionPool")
def test_check_database(mock_pool):

    pool = mock_pool.return_value

    connection = pool.connection.return_value.__enter__.return_value

    connection.execute.return_value.fetchone.return_value = (1,)

    assert check_database(pool) is True

    connection.execute.assert_called_once_with("SELECT 1")