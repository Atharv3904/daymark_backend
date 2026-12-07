from datetime import UTC, date, datetime, time
from uuid import UUID

from psycopg import Connection


class CalendarRepository:
    def get_manual_completions_map(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        start_date: date,
        end_date: date,
    ) -> dict[date, datetime]:
        """Returns {local_date: completed_at} for the given inclusive date range."""
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT local_date, completed_at
                FROM manual_day_completions
                WHERE user_id = %s
                  AND local_date >= %s
                  AND local_date <= %s
                ORDER BY local_date ASC
                """,
                (user_id, start_date, end_date),
            )
            return {row[0]: row[1] for row in cursor.fetchall()}

    def get_manual_completion_at(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        local_date: date,
    ) -> datetime | None:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT completed_at
                FROM manual_day_completions
                WHERE user_id = %s AND local_date = %s
                """,
                (user_id, local_date),
            )
            row = cursor.fetchone()
            return row[0] if row is not None else None

    def upsert_manual_completion(
        self,
        connection: Connection,
        *,
        record_id: UUID,
        user_id: UUID,
        local_date: date,
    ) -> datetime:
        """Inserts a manual day completion idempotently and returns completed_at."""
        now = datetime.now(UTC)
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO manual_day_completions (
                        id, user_id, local_date, completed_at, created_at, updated_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (user_id, local_date) DO NOTHING
                    """,
                    (record_id, user_id, local_date, now, now, now),
                )
        existing = self.get_manual_completion_at(
            connection,
            user_id=user_id,
            local_date=local_date,
        )
        assert existing is not None
        return existing

    def delete_manual_completion(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        local_date: date,
    ) -> bool:
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    DELETE FROM manual_day_completions
                    WHERE user_id = %s AND local_date = %s
                    """,
                    (user_id, local_date),
                )
                return cursor.rowcount > 0

    def get_current_day_overdue_count(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        current_local_date: date,
        current_local_time: time,
    ) -> int:
        """Counts active tasks due today whose end_time has already passed."""
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT COUNT(*)
                FROM tasks
                WHERE user_id = %s
                  AND deleted_at IS NULL
                  AND due_date = %s
                  AND status IN ('pending', 'in_progress')
                  AND end_time IS NOT NULL
                  AND end_time < %s
                """,
                (user_id, current_local_date, current_local_time),
            )
            row = cursor.fetchone()
            return int(row[0]) if row is not None else 0
