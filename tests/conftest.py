from collections.abc import Generator
from pathlib import Path
from urllib.parse import urlparse, urlunparse

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg_pool import ConnectionPool

from app.core.config import settings
from app.core.database import get_db_connection
from app.main import app


def _build_test_db_url(
    base_url: str, test_db_name: str = "daymark_test_db"
) -> tuple[str, str, str]:
    parsed = urlparse(base_url)
    admin_url = urlunparse(parsed._replace(path="/postgres"))
    test_url = urlunparse(parsed._replace(path=f"/{test_db_name}"))
    return admin_url, test_url, test_db_name


@pytest.fixture(scope="session")
def test_pool() -> Generator[ConnectionPool, None, None]:
    admin_url, test_url, test_db_name = _build_test_db_url(settings.database_url)

    with psycopg.connect(admin_url, autocommit=True) as admin_conn:
        with admin_conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM pg_database WHERE datname = %s",
                (test_db_name,),
            )
            if cur.fetchone() is None:
                cur.execute(f'CREATE DATABASE "{test_db_name}"')

    m1 = Path("migrations/001_create_users_and_profiles.sql").read_text()
    m2 = Path("migrations/002_create_auth_tokens.sql").read_text()
    m3 = Path("migrations/003_update_profiles_and_settings.sql").read_text()
    m4 = Path("migrations/004_create_tasks_and_categories.sql").read_text()
    m5 = Path("migrations/005_create_manual_day_completions.sql").read_text()
    m6 = Path("migrations/006_add_productivity_indexes.sql").read_text()
    with psycopg.connect(test_url, autocommit=True) as setup_conn:
        # Ensure test DB matches live daymark_db schema (no profiles.id).
        setup_conn.execute(
            """
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_schema = 'public'
                      AND table_name = 'profiles'
                      AND column_name = 'id'
                ) THEN
                    DROP TABLE IF EXISTS tasks, categories, password_reset_tokens, refresh_tokens, profiles, users CASCADE;
                END IF;
            END $$;
            """
        )
        setup_conn.execute(m1)
        setup_conn.execute(m2)
        setup_conn.execute(m3)
        setup_conn.execute(m4)
        setup_conn.execute(m5)
        setup_conn.execute(m6)

    pool = ConnectionPool(conninfo=test_url, min_size=1, max_size=3, open=True)
    pool.wait(timeout=10)
    try:
        yield pool
    finally:
        pool.close()


@pytest.fixture()
def db_connection(
    test_pool: ConnectionPool,
) -> Generator[psycopg.Connection, None, None]:
    with test_pool.connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM manual_day_completions")
            cur.execute("DELETE FROM tasks")
            cur.execute("DELETE FROM categories WHERE is_built_in = FALSE")
            cur.execute("DELETE FROM password_reset_tokens")
            cur.execute("DELETE FROM refresh_tokens")
            cur.execute("DELETE FROM profiles")
            cur.execute("DELETE FROM users")
        conn.commit()
        yield conn


@pytest.fixture()
def client(
    db_connection: psycopg.Connection,
) -> Generator[TestClient, None, None]:
    def _override_db() -> Generator[psycopg.Connection, None, None]:
        yield db_connection

    app.dependency_overrides[get_db_connection] = _override_db
    try:
        yield TestClient(app, raise_server_exceptions=False)
    finally:
        app.dependency_overrides.clear()
