from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from psycopg import Connection


class ProfileRepository:
    _PROFILE_COLUMNS = (
        "p.user_id, u.email, p.full_name, p.profile_photo_path, "
        "p.timezone, p.theme_preference, p.created_at, p.updated_at"
    )

    _ALLOWED_PROFILE_FIELDS = frozenset({"full_name", "timezone"})
    _ALLOWED_SETTINGS_FIELDS = frozenset(
        {
            "timezone",
            "theme_preference",
            "global_notifications_enabled",
            "daily_reminder_enabled",
            "daily_reminder_time",
        }
    )

    def get_profile_by_user_id(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> tuple[Any, ...] | None:
        with connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT {self._PROFILE_COLUMNS}
                FROM profiles p
                JOIN users u ON u.id = p.user_id
                WHERE p.user_id = %s
                """,
                (user_id,),
            )
            return cursor.fetchone()

    def update_profile_fields(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        fields: dict[str, Any],
    ) -> tuple[Any, ...] | None:
        updates = {
            k: v for k, v in fields.items() if k in self._ALLOWED_PROFILE_FIELDS
        }
        if not updates:
            return self.get_profile_by_user_id(connection, user_id=user_id)

        now = datetime.now(UTC)
        assignments = [f"{col} = %s" for col in updates]
        assignments.extend(["updated_at = %s", "updated_by = %s"])
        params = [*updates.values(), now, user_id, user_id]

        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    UPDATE profiles
                    SET {', '.join(assignments)}
                    WHERE user_id = %s
                    RETURNING user_id
                    """,
                    params,
                )
                if cursor.fetchone() is None:
                    return None

        return self.get_profile_by_user_id(connection, user_id=user_id)

    def update_photo_path(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        photo_path: str | None,
    ) -> tuple[Any, ...] | None:
        now = datetime.now(UTC)
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE profiles
                    SET profile_photo_path = %s,
                        updated_at = %s,
                        updated_by = %s
                    WHERE user_id = %s
                    RETURNING user_id
                    """,
                    (photo_path, now, user_id, user_id),
                )
                if cursor.fetchone() is None:
                    return None

        return self.get_profile_by_user_id(connection, user_id=user_id)

    def get_settings_by_user_id(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> tuple[Any, ...] | None:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT timezone, theme_preference,
                       global_notifications_enabled, daily_reminder_enabled,
                       daily_reminder_time, updated_at
                FROM profiles
                WHERE user_id = %s
                """,
                (user_id,),
            )
            return cursor.fetchone()

    def update_settings_fields(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        fields: dict[str, Any],
    ) -> tuple[Any, ...] | None:
        updates = {
            k: v for k, v in fields.items() if k in self._ALLOWED_SETTINGS_FIELDS
        }
        if not updates:
            return self.get_settings_by_user_id(connection, user_id=user_id)

        now = datetime.now(UTC)
        assignments = [f"{col} = %s" for col in updates]
        assignments.extend(["updated_at = %s", "updated_by = %s"])
        params = [*updates.values(), now, user_id, user_id]

        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    f"""
                    UPDATE profiles
                    SET {', '.join(assignments)}
                    WHERE user_id = %s
                    RETURNING timezone, theme_preference,
                              global_notifications_enabled,
                              daily_reminder_enabled,
                              daily_reminder_time, updated_at
                    """,
                    params,
                )
                return cursor.fetchone()
