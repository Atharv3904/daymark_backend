from datetime import UTC, date, datetime, time
from typing import Any
from uuid import UUID

from psycopg import Connection


class TaskRepository:
    _TASK_COLUMNS = (
        "t.id, t.user_id, t.category_id, c.name AS category_name, "
        "t.title, t.description, t.start_date, t.due_date, "
        "t.start_time, t.end_time, t.priority, t.status, "
        "t.completed_at, t.created_at, t.updated_at"
    )

    _ALLOWED_TASK_FIELDS = frozenset(
        {
            "category_id",
            "title",
            "description",
            "start_date",
            "due_date",
            "start_time",
            "end_time",
            "priority",
            "status",
            "completed_at",
        }
    )

    def list_categories(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> list[tuple[Any, ...]]:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, name, is_built_in, created_at, updated_at
                FROM categories
                WHERE is_built_in = TRUE OR user_id = %s
                ORDER BY is_built_in DESC, LOWER(name) ASC
                """,
                (user_id,),
            )
            return cursor.fetchall()

    def get_category_by_id(
        self,
        connection: Connection,
        *,
        category_id: UUID,
        user_id: UUID,
    ) -> tuple[Any, ...] | None:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, user_id, name, is_built_in, created_at, updated_at
                FROM categories
                WHERE id = %s AND (is_built_in = TRUE OR user_id = %s)
                """,
                (category_id, user_id),
            )
            return cursor.fetchone()

    def create_category(
        self,
        connection: Connection,
        *,
        category_id: UUID,
        user_id: UUID,
        name: str,
    ) -> tuple[Any, ...]:
        now = datetime.now(UTC)
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO categories (id, user_id, name, is_built_in, created_at, updated_at)
                    VALUES (%s, %s, %s, FALSE, %s, %s)
                    RETURNING id, name, is_built_in, created_at, updated_at
                    """,
                    (category_id, user_id, name, now, now),
                )
                return cursor.fetchone()  # type: ignore[return-value]

    def update_category(
        self,
        connection: Connection,
        *,
        category_id: UUID,
        user_id: UUID,
        name: str,
    ) -> tuple[Any, ...] | None:
        now = datetime.now(UTC)
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE categories
                    SET name = %s, updated_at = %s
                    WHERE id = %s AND user_id = %s AND is_built_in = FALSE
                    RETURNING id, name, is_built_in, created_at, updated_at
                    """,
                    (name, now, category_id, user_id),
                )
                return cursor.fetchone()

    def delete_category(
        self,
        connection: Connection,
        *,
        category_id: UUID,
        user_id: UUID,
    ) -> bool:
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    DELETE FROM categories
                    WHERE id = %s AND user_id = %s AND is_built_in = FALSE
                    RETURNING id
                    """,
                    (category_id, user_id),
                )
                return cursor.fetchone() is not None

    def get_task_by_id(
        self,
        connection: Connection,
        *,
        task_id: UUID,
        user_id: UUID,
    ) -> tuple[Any, ...] | None:
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT {self._TASK_COLUMNS}
                FROM tasks t
                LEFT JOIN categories c ON c.id = t.category_id
                WHERE t.id = %s AND t.user_id = %s AND t.deleted_at IS NULL
                """,
                (task_id, user_id),
            )
            return cursor.fetchone()

    def list_tasks(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        status_filter: str | None = None,
        due_date_filter: date | None = None,
        category_id_filter: UUID | None = None,
    ) -> list[tuple[Any, ...]]:
        conditions = ["t.user_id = %s", "t.deleted_at IS NULL"]
        params: list[Any] = [user_id]
        if status_filter is not None:
            conditions.append("t.status = %s")
            params.append(status_filter)
        if due_date_filter is not None:
            conditions.append("t.due_date = %s")
            params.append(due_date_filter)
        if category_id_filter is not None:
            conditions.append("t.category_id = %s")
            params.append(category_id_filter)

        where_clause = " AND ".join(conditions)
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT {self._TASK_COLUMNS}
                FROM tasks t
                LEFT JOIN categories c ON c.id = t.category_id
                WHERE {where_clause}
                ORDER BY
                    t.due_date ASC NULLS LAST,
                    COALESCE(t.start_time, t.end_time) ASC NULLS LAST,
                    CASE t.priority
                        WHEN 'urgent' THEN 4
                        WHEN 'high' THEN 3
                        WHEN 'medium' THEN 2
                        ELSE 1
                    END DESC,
                    t.created_at ASC
                """,
                params,
            )
            return cursor.fetchall()

    def create_task(
        self,
        connection: Connection,
        *,
        task_id: UUID,
        user_id: UUID,
        category_id: UUID | None,
        title: str,
        description: str | None,
        start_date: date | None,
        due_date: date | None,
        start_time: time | None,
        end_time: time | None,
        priority: str,
    ) -> tuple[Any, ...]:
        now = datetime.now(UTC)
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO tasks (
                        id, user_id, category_id, title, description,
                        start_date, due_date, start_time, end_time,
                        priority, status, created_at, updated_at
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'pending', %s, %s)
                    """,
                    (
                        task_id,
                        user_id,
                        category_id,
                        title,
                        description,
                        start_date,
                        due_date,
                        start_time,
                        end_time,
                        priority,
                        now,
                        now,
                    ),
                )
        row = self.get_task_by_id(connection, task_id=task_id, user_id=user_id)
        assert row is not None
        return row

    def update_task(
        self,
        connection: Connection,
        *,
        task_id: UUID,
        user_id: UUID,
        fields: dict[str, Any],
    ) -> tuple[Any, ...] | None:
        updates = {
            k: v for k, v in fields.items() if k in self._ALLOWED_TASK_FIELDS
        }
        if not updates:
            return self.get_task_by_id(
                connection,
                task_id=task_id,
                user_id=user_id,
            )

        now = datetime.now(UTC)
        assignments = [f"{col} = %s" for col in updates]
        assignments.append("updated_at = %s")
        params = [*updates.values(), now, task_id, user_id]

        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    UPDATE tasks
                    SET {', '.join(assignments)}
                    WHERE id = %s AND user_id = %s AND deleted_at IS NULL
                    RETURNING id
                    """,
                    params,
                )
                if cursor.fetchone() is None:
                    return None

        return self.get_task_by_id(connection, task_id=task_id, user_id=user_id)

    def soft_delete_task(
        self,
        connection: Connection,
        *,
        task_id: UUID,
        user_id: UUID,
    ) -> bool:
        now = datetime.now(UTC)
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE tasks
                    SET deleted_at = %s, updated_at = %s
                    WHERE id = %s AND user_id = %s AND deleted_at IS NULL
                    RETURNING id
                    """,
                    (now, now, task_id, user_id),
                )
                return cursor.fetchone() is not None

    def get_daily_task_counts(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        selected_date: date,
        current_local_date: date,
        current_local_time: time,
    ) -> tuple[int, int, int, int]:
        """Returns (total, completed, pending, overdue) using authoritative rules."""
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    COUNT(*) FILTER (
                        WHERE due_date = %s AND status <> 'cancelled'
                    ) AS total_count,
                    COUNT(*) FILTER (
                        WHERE due_date = %s AND status = 'completed'
                    ) AS completed_count,
                    COUNT(*) FILTER (
                        WHERE due_date = %s AND status IN ('pending', 'in_progress')
                    ) AS pending_count,
                    COUNT(*) FILTER (
                        WHERE status IN ('pending', 'in_progress')
                          AND due_date IS NOT NULL
                          AND (
                              due_date < %s
                              OR (
                                  due_date = %s
                                  AND end_time IS NOT NULL
                                  AND end_time < %s
                              )
                          )
                    ) AS overdue_count
                FROM tasks
                WHERE user_id = %s AND deleted_at IS NULL
                """,
                (
                    selected_date,
                    selected_date,
                    selected_date,
                    current_local_date,
                    current_local_date,
                    current_local_time,
                    user_id,
                ),
            )
            row = cursor.fetchone()
            assert row is not None
            return int(row[0]), int(row[1]), int(row[2]), int(row[3])

    def get_upcoming_tasks(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        selected_date: date,
        current_local_date: date,
        current_local_time: time,
        limit: int = 5,
    ) -> list[tuple[Any, ...]]:
        """Returns bounded, ordered upcoming active tasks excluding overdue tasks."""
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT {self._TASK_COLUMNS}
                FROM tasks t
                LEFT JOIN categories c ON c.id = t.category_id
                WHERE t.user_id = %s
                  AND t.deleted_at IS NULL
                  AND t.status IN ('pending', 'in_progress')
                  AND t.due_date IS NOT NULL
                  AND t.due_date >= %s
                  AND (
                      t.due_date > %s
                      OR (
                          t.due_date = %s
                          AND (t.end_time IS NULL OR t.end_time >= %s)
                      )
                  )
                ORDER BY
                    t.due_date ASC,
                    COALESCE(t.start_time, t.end_time) ASC NULLS LAST,
                    CASE t.priority
                        WHEN 'urgent' THEN 4
                        WHEN 'high' THEN 3
                        WHEN 'medium' THEN 2
                        ELSE 1
                    END DESC,
                    t.created_at ASC
                LIMIT %s
                """,
                (
                    user_id,
                    selected_date,
                    current_local_date,
                    current_local_date,
                    current_local_time,
                    limit,
                ),
            )
            return cursor.fetchall()
