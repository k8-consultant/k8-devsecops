import json
import os

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError


class SecretRetrievalError(RuntimeError):
    """Raised when database credentials cannot be retrieved."""


def get_database_credentials() -> dict:
    secret_id = os.getenv("DB_SECRET_ID")
    if not secret_id:
        raise SecretRetrievalError("DB_SECRET_ID is required")

    try:
        client = boto3.client(
            "secretsmanager",
            region_name=os.getenv("AWS_REGION", "eu-west-2"),
            config=Config(
                connect_timeout=3,
                read_timeout=5,
                retries={"mode": "standard", "total_max_attempts": 3},
            ),
        )
        try:
            response = client.get_secret_value(
                SecretId=secret_id, VersionStage="AWSCURRENT"
            )
        finally:
            client.close()

        credentials = json.loads(response["SecretString"])
    except (BotoCoreError, ClientError, KeyError, ValueError, TypeError):
        raise SecretRetrievalError("Unable to retrieve database credentials") from None

    if not isinstance(credentials, dict):
        raise SecretRetrievalError("Invalid database secret format")

    for field in ("host", "dbname", "username", "password"):
        value = credentials.get(field)
        if not isinstance(value, str) or not value:
            raise SecretRetrievalError(f"Invalid or missing database field: {field}")

    port = credentials.get("port")
    if type(port) is not int or not 1 <= port <= 65535:
        raise SecretRetrievalError("Invalid database port")

    return credentials
