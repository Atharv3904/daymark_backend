from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import psycopg
import pytest

import app.modules.insights.service as insights_service_module
from app.modules.insights.repository import ProductivityRepository
from app.modules.insights.service import ProductivityService


def _insert_user(conn: psycopg.Connection, *, email: str) -> UUID:
    user_id = uuid4()
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (id, email, password_hash)
                VALUES (%s, %s, %s)
                """,
                (user_id, email, "hashed-password"),
            )
            cur.execute(
                """
                INSERT INTO profiles (user_id, full_name, timezone)
                VALUES (%s, %s, %s)
                """,
                (user_id, "Test User", "Asia/Kolkata"),
            )
    return user_id


def test_migration_006_is_idempotent_and_creates_index_and_constraint(
    db_connection: psycopg.Connection,
) -> None:
    sql = Path("migrations/006_add_productivity_indexes.sql").read_text()
    db_connection.execute(sql)
    db_connection.commit()

    with db_connection.cursor() as cur:
        cur.execute(
            """
            SELECT 1
            FROM pg_indexes
            WHERE schemaname = 'public'
              AND tablename = 'tasks'
              AND indexname = 'tasks_productivity_agg_idx'
            """
        )
        assert cur.fetchone() is not None

        cur.execute(
            """
            SELECT 1
            FROM pg_constraint
            WHERE conname = 'profiles_timezone_non_empty_check'
              AND conrelid = 'profiles'::regclass
            """
        )
        assert cur.fetchone() is not None


def test_profiles_timezone_constraint_rejects_blank_timezone(
    db_connection: psycopg.Connection,
) -> None:
    user_id = _insert_user(db_connection, email="tz-check@example.com")
    with pytest.raises(psycopg.errors.CheckViolation):
        with db_connection.transaction():
            with db_connection.cursor() as cur:
                cur.execute(
                    "UPDATE profiles SET timezone = %s WHERE user_id = %s",
                    ("   ", user_id),
                )


def test_manual_day_completions_uniqueness_and_cascade(
    db_connection: psycopg.Connection,
) -> None:
    user_id = _insert_user(db_connection, email="manual-db@example.com")
    target_date = date(2026, 12, 8)

    with db_connection.transaction():
        with db_connection.cursor() as cur:
            cur.execute(
                """
                INSERT INTO manual_day_completions (id, user_id, local_date)
                VALUES (%s, %s, %s)
                """,
                (uuid4(), user_id, target_date),
            )

    with pytest.raises(psycopg.errors.UniqueViolation):
        with db_connection.transaction():
            with db_connection.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO manual_day_completions (id, user_id, local_date)
                    VALUES (%s, %s, %s)
                    """,
                    (uuid4(), user_id, target_date),
                )

    with db_connection.transaction():
        with db_connection.cursor() as cur:
            cur.execute("DELETE FROM users WHERE id = %s", (user_id,))

    with db_connection.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) FROM manual_day_completions WHERE user_id = %s",
            (user_id,),
        )
        row = cur.fetchone()
        assert row is not None and row[0] == 0


def test_productivity_repository_user_isolation_and_task_filters(
    db_connection: psycopg.Connection,
) -> None:
    user_a = _insert_user(db_connection, email="user-a@example.com")
    user_b = _insert_user(db_connection, email="user-b@example.com")
    target_date = date(2026, 12, 8)

    with db_connection.transaction():
        with db_connection.cursor() as cur:
            # Eligible + completed for user A
            cur.execute(
                """
                INSERT INTO tasks (id, user_id, title, due_date, status)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (uuid4(), user_a, "A done", target_date, "completed"),
            )
            # Eligible + pending for user A
            cur.execute(
                """
                INSERT INTO tasks (id, user_id, title, due_date, status)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (uuid4(), user_a, "A pending", target_date, "pending"),
            )
            # Cancelled for user A (must be excluded)
            cur.execute(
                """
                INSERT INTO tasks (id, user_id, title, due_date, status)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (uuid4(), user_a, "A cancelled", target_date, "cancelled"),
            )
            # Soft-deleted for user A (must be excluded)
            cur.execute(
                """
                INSERT INTO tasks (id, user_id, title, due_date, status, deleted_at)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    uuid4(),
                    user_a,
                    "A deleted",
                    target_date,
                    "completed",
                    datetime.now(UTC),
                ),
            )
            # Undated for user A (must be excluded)
            cur.execute(
                """
                INSERT INTO tasks (id, user_id, title, due_date, status)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (uuid4(), user_a, "A undated", None, "completed"),
            )
            # Completed for user B (must be isolated from user A)
            cur.execute(
                """
                INSERT INTO tasks (id, user_id, title, due_date, status)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (uuid4(), user_b, "B done", target_date, "completed"),
            )

    repo = ProductivityRepository()
    aggregates_a = repo.get_daily_aggregates(db_connection, user_id=user_a)
    aggregates_b = repo.get_daily_aggregates(db_connection, user_id=user_b)

    assert aggregates_a == [(target_date, 2, 1)]
    assert aggregates_b == [(target_date, 1, 1)]


def test_is_productive_day_precedence_and_manual_override() -> None:
    assert ProductivityService.is_productive_day(
        completed=0, eligible=0, has_manual_completion=True
    ) is False
    assert ProductivityService.is_productive_day(
        completed=1, eligible=2, has_manual_completion=False
    ) is False
    assert ProductivityService.is_productive_day(
        completed=1, eligible=2, has_manual_completion=True
    ) is True


def test_productivity_service_integrates_manual_day_completions_and_undo(
    db_connection: psycopg.Connection,
) -> None:
    user_a = _insert_user(db_connection, email="manual-svc-a@example.com")
    user_b = _insert_user(db_connection, email="manual-svc-b@example.com")

    service = ProductivityService()
    _, _, now_local = service.resolve_timezone_and_today(db_connection, user_id=user_a)
    today = now_local.date()
    yesterday = today - timedelta(days=1)
    two_days_ago = today - timedelta(days=2)

    with db_connection.transaction():
        with db_connection.cursor() as cur:
            # yesterday: 1 of 2 completed (50% -> not productive automatically)
            cur.execute(
                """
                INSERT INTO tasks (id, user_id, title, due_date, status)
                VALUES (%s, %s, %s, %s, %s), (%s, %s, %s, %s, %s)
                """,
                (
                    uuid4(), user_a, "Y done", yesterday, "completed",
                    uuid4(), user_a, "Y pending", yesterday, "pending",
                ),
            )
            # Manual completion on yesterday (should qualify yesterday) and two_days_ago (0 tasks -> must stay non-productive)
            cur.execute(
                """
                INSERT INTO manual_day_completions (id, user_id, local_date)
                VALUES (%s, %s, %s), (%s, %s, %s), (%s, %s, %s)
                """,
                (
                    uuid4(), user_a, yesterday,
                    uuid4(), user_a, two_days_ago,
                    uuid4(), user_b, today,
                ),
            )

    repo = ProductivityRepository()
    assert repo.get_manual_completion_dates(
        db_connection,
        user_id=user_a,
        start_date=yesterday,
        end_date=today,
    ) == {yesterday}

    streaks = service.get_streaks(db_connection, user_id=user_a)
    assert streaks.current_streak == 1
    assert streaks.longest_streak == 1
    assert streaks.total_productive_days == 1

    overview = service.get_overview(db_connection, user_id=user_a, selected_date=yesterday)
    assert overview.daily_completion_percentage == 50
    assert overview.streaks.total_productive_days == 1

    weekly = service.get_weekly_summary(db_connection, user_id=user_a, selected_date=yesterday)
    y_point = next(d for d in weekly.days if d.date == yesterday)
    assert y_point.completion_percentage == 50
    assert y_point.is_productive is True

    heatmap = service.get_heatmap(
        db_connection,
        user_id=user_a,
        start_date=two_days_ago,
        end_date=today,
    )
    assert len(heatmap) == 1
    assert heatmap[0].date == yesterday
    assert heatmap[0].completion_percentage == 50
    assert heatmap[0].is_productive is True

    # Undo manual completion -> reverts to task-derived (not productive)
    with db_connection.transaction():
        with db_connection.cursor() as cur:
            cur.execute(
                "DELETE FROM manual_day_completions WHERE user_id = %s AND local_date = %s",
                (user_a, yesterday),
            )

    streaks_after_undo = service.get_streaks(db_connection, user_id=user_a)
    assert streaks_after_undo.current_streak == 0
    assert streaks_after_undo.total_productive_days == 0


@pytest.mark.parametrize(
    ("utc_now", "expected_local_date", "expected_offset_hours"),
    [
        # Spring-forward (2026-03-08 02:00 EST -> 03:00 EDT in America/New_York):
        # 04:30 UTC is still 2026-03-07 23:30 EST (-5h)
        (datetime(2026, 3, 8, 4, 30, tzinfo=UTC), date(2026, 3, 7), -5),
        # 07:30 UTC is 2026-03-08 03:30 EDT (-4h) after spring-forward
        (datetime(2026, 3, 8, 7, 30, tzinfo=UTC), date(2026, 3, 8), -4),
        # Fall-back (2026-11-01 02:00 EDT -> 01:00 EST in America/New_York):
        # 05:30 UTC is 2026-11-01 01:30 EDT (-4h)
        (datetime(2026, 11, 1, 5, 30, tzinfo=UTC), date(2026, 11, 1), -4),
        # 06:30 UTC is 2026-11-01 01:30 EST (-5h)
        (datetime(2026, 11, 1, 6, 30, tzinfo=UTC), date(2026, 11, 1), -5),
        # 2026-11-02 04:30 UTC is still 2026-11-01 23:30 EST (-5h), not Nov 2
        (datetime(2026, 11, 2, 4, 30, tzinfo=UTC), date(2026, 11, 1), -5),
    ],
)
def test_dst_boundary_timezone_resolution_and_streak_day_boundary(
    db_connection: psycopg.Connection,
    monkeypatch: pytest.MonkeyPatch,
    utc_now: datetime,
    expected_local_date: date,
    expected_offset_hours: int,
) -> None:
    user_id = _insert_user(
        db_connection,
        email=f"dst-{utc_now.strftime('%Y%m%d%H%M')}@example.com",
    )
    with db_connection.transaction():
        with db_connection.cursor() as cur:
            cur.execute(
                "UPDATE profiles SET timezone = %s WHERE user_id = %s",
                ("America/New_York", user_id),
            )
            # Yesterday relative to expected_local_date is productive;
            # expected_local_date itself has 1 pending task (must not break streak).
            yesterday_local = expected_local_date - timedelta(days=1)
            cur.execute(
                """
                INSERT INTO tasks (id, user_id, title, due_date, status)
                VALUES (%s, %s, %s, %s, %s), (%s, %s, %s, %s, %s)
                """,
                (
                    uuid4(), user_id, "DST yesterday done", yesterday_local, "completed",
                    uuid4(), user_id, "DST today pending", expected_local_date, "pending",
                ),
            )

    class _FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            if tz is None:
                return utc_now.replace(tzinfo=None)
            return utc_now.astimezone(tz)

    monkeypatch.setattr(insights_service_module, "datetime", _FrozenDateTime)

    service = ProductivityService()
    tz_name, tz_info, now_local = service.resolve_timezone_and_today(
        db_connection,
        user_id=user_id,
    )
    assert tz_name == "America/New_York"
    assert tz_info == ZoneInfo("America/New_York")
    assert now_local.date() == expected_local_date
    assert now_local.utcoffset() == timedelta(hours=expected_offset_hours)

    overview = service.get_overview(db_connection, user_id=user_id)
    assert overview.date == expected_local_date
    assert overview.timezone == "America/New_York"
    assert overview.streaks.current_streak == 1
    assert overview.streaks.total_productive_days == 1
