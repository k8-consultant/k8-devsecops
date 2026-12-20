import json
from unittest.mock import patch

from secrets_manager import get_database_credentials


@patch("secrets_manager.boto3.client")
def test_get_database_credentials(mock_boto3, monkeypatch):

    monkeypatch.setenv(
        "DB_SECRET_ID",
        "kernlume/dev/fastapi/database"
    )

    mock_credentials = {
        "host": "test.database.local",
        "port": 5432,
        "dbname": "devsecops",
        "username": "fastapi_user",
        "password": "mock-password"
    }

    mock_client = mock_boto3.return_value

    mock_client.get_secret_value.return_value = {
        "SecretString": json.dumps(mock_credentials)
    }

    credentials = get_database_credentials()

    assert credentials == mock_credentials

    mock_client.get_secret_value.assert_called_once_with(
        SecretId="kernlume/dev/fastapi/database",
        VersionStage="AWSCURRENT"
    )