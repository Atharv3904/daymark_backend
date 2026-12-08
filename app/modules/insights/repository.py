from datetime import date
from uuid import UUID

from psycopg import Connection


class ProductivityRepository:
    def get_user_timezone(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> str:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT COALESCE(NULLIF(TRIM(timezone), ''), 'Asia/Kolkata')
                FROM profiles
                WHERE user_id = %s
                """,
                (user_id,),
            )
            row = cursor.fetchone()
            return str(row[0]) if row is not None else "Asia/Kolkata"

    def get_daily_aggregates(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[tuple[date, int, int]]:
        """Returns [(due_date, eligible_count, completed_count)] in one query."""
        conditions = [
            "user_id = %s",
            "deleted_at IS NULL",
            "due_date IS NOT NULL",
            "status <> 'cancelled'",
        ]
        params: list[object] = [user_id]
        if start_date is not None:
            conditions.append("due_date >= %s")
            params.append(start_date)
        if end_date is not None:
            conditions.append("due_date <= %s")
            params.append(end_date)

        where_clause = " AND ".join(conditions)
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT
                    due_date,
                    COUNT(*) AS eligible_count,
                    COUNT(*) FILTER (WHERE status = 'completed') AS completed_count
                FROM tasks
                WHERE {where_clause}
                GROUP BY due_date
                ORDER BY due_date ASC
                """,
                params,
            )
            return [
                (row[0], int(row[1]), int(row[2]))
                for row in cursor.fetchall()
            ]

    def get_manual_completion_dates(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> set[date]:
        """Returns distinct local_date values manually completed by the user."""
        conditions = ["user_id = %s"]
        params: list[object] = [user_id]
        if start_date is not None:
            conditions.append("local_date >= %s")
            params.append(start_date)
        if end_date is not None:
            conditions.append("local_date <= %s")
            params.append(end_date)

        where_clause = " AND ".join(conditions)
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT local_date
                FROM manual_day_completions
                WHERE {where_clause}
                """,
                params,
            )
            return {row[0] for row in cursor.fetchall()}
