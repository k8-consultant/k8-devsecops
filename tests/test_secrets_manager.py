import json
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from secrets_manager import get_database_credentials, SecretRetrievalError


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

def test_missing_secret_id(monkeypatch):
    monkeypatch.delenv("DB_SECRET_ID", raising=False)
    with pytest.raises(SecretRetrievalError, match="DB_SECRET_ID"):
        get_database_credentials()


@pytest.mark.parametrize("payload", ["not-json", "[]", '{"host":"test"}'])
@patch("secrets_manager.boto3.client")
def test_invalid_secret(mock_boto3, payload, monkeypatch):
    monkeypatch.setenv("DB_SECRET_ID", "test-secret")
    mock_boto3.return_value.get_secret_value.return_value = {"SecretString": payload}
    with pytest.raises(SecretRetrievalError):
        get_database_credentials()


@patch("secrets_manager.boto3.client")
def test_access_denied(mock_boto3, monkeypatch):
    monkeypatch.setenv("DB_SECRET_ID", "test-secret")
    mock_boto3.return_value.get_secret_value.side_effect = ClientError(
        {"Error": {"Code": "AccessDeniedException", "Message": "test error"}},
        "GetSecretValue",
    )
    with pytest.raises(SecretRetrievalError, match="Unable to retrieve database credentials"):
        get_database_credentials()
