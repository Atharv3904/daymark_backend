from collections.abc import Generator

from psycopg import Connection
from psycopg_pool import ConnectionPool

from app.core.config import settings

pool = ConnectionPool(
    conninfo=settings.database_url,
    min_size=1,
    max_size=5,
    open=False,
)


def get_db_connection() -> Generator[Connection, None, None]:
    """Yield a pooled PostgreSQL connection for FastAPI route dependencies."""
    with pool.connection() as connection:
        yield connection



def get_db_connection() -> Generator[Connection, None, None]:
    """Yield a pooled PostgreSQL connection for FastAPI route dependencies."""
    with pool.connection() as connection:
        yield connection