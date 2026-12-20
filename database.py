
import os

from psycopg_pool import ConnectionPool

from secrets_manager import get_database_credentials


def create_connection_pool() -> ConnectionPool:

    credentials = get_database_credentials()

    return ConnectionPool(
        kwargs={
            "host": credentials["host"],
            "port": credentials["port"],
            "dbname": credentials["dbname"],
            "user": credentials["username"],
            "password": credentials["password"],
            "sslmode": "verify-full",
            "sslrootcert": os.environ["DB_SSL_ROOT_CERT"],
            "connect_timeout": 5,
            "options": "-c statement_timeout=5000"
        },
        min_size=1,
        max_size=5,
        timeout=3,
        max_idle=300,
        open=False
    )


def check_database(pool: ConnectionPool) -> bool:

    with pool.connection() as connection:

        result = connection.execute("SELECT 1").fetchone()

        return result == (1,)