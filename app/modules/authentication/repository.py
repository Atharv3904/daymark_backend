from datetime import UTC, datetime
from uuid import UUID, uuid4

from psycopg import Connection
from psycopg.errors import UniqueViolation

from app.core.exceptions import (
    DuplicateEmailError,
    InvalidResetTokenError,
    UnauthorizedError,
)


class AuthRepository:
    def create_user_and_profile(
        self,
        connection: Connection,
        *,
        email: str,
        password_hash: str,
    ) -> tuple[UUID, str]:
        user_id = uuid4()

        try:
            with connection.transaction():
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO users (
                            id, email, password_hash, created_by, updated_by
                        )
                        VALUES (%s, %s, %s, %s, %s)
                        RETURNING id, email
                        """,
                        (user_id, email, password_hash, user_id, user_id),
                    )
                    row = cursor.fetchone()

                    cursor.execute(
                        """
                        INSERT INTO profiles (user_id, created_by, updated_by)
                        VALUES (%s, %s, %s)
                        """,
                        (user_id, user_id, user_id),
                    )
        except UniqueViolation as exc:
            raise DuplicateEmailError() from exc

        assert row is not None
        return row[0], row[1]

    def get_user_by_email(
        self,
        connection: Connection,
        *,
        email: str,
    ) -> tuple[UUID, str, str] | None:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, email, password_hash
                FROM users
                WHERE email = %s
                """,
                (email,),
            )
            row = cursor.fetchone()
        if row is None:
            return None
        return row[0], row[1], row[2]

    def get_user_by_id(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> tuple[UUID, str] | None:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, email
                FROM users
                WHERE id = %s
                """,
                (user_id,),
            )
            row = cursor.fetchone()
        if row is None:
            return None
        return row[0], row[1]

    def get_user_credentials_by_id(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> tuple[UUID, str, str] | None:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, email, password_hash
                FROM users
                WHERE id = %s
                """,
                (user_id,),
            )
            row = cursor.fetchone()
        if row is None:
            return None
        return row[0], row[1], row[2]

    def update_password_and_revoke_tokens(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        new_password_hash: str,
    ) -> None:
        now = datetime.now(UTC)
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE users
                    SET password_hash = %s,
                        updated_at = %s,
                        updated_by = %s
                    WHERE id = %s
                    """,
                    (new_password_hash, now, user_id, user_id),
                )
                cursor.execute(
                    """
                    UPDATE refresh_tokens
                    SET revoked_at = COALESCE(revoked_at, %s),
                        updated_at = %s,
                        updated_by = %s
                    WHERE user_id = %s AND revoked_at IS NULL
                    """,
                    (now, now, user_id, user_id),
                )

    def delete_user_account(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> str | None:
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT profile_photo_path
                    FROM profiles
                    WHERE user_id = %s
                    """,
                    (user_id,),
                )
                photo_row = cursor.fetchone()
                photo_path: str | None = photo_row[0] if photo_row else None

                cursor.execute(
                    """
                    DELETE FROM users
                    WHERE id = %s
                    RETURNING id
                    """,
                    (user_id,),
                )
                if cursor.fetchone() is None:
                    raise UnauthorizedError("Account no longer exists.")

        return photo_path

    def create_refresh_token(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        family_id: UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> UUID:
        token_id = uuid4()
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO refresh_tokens (
                        id, user_id, family_id, token_hash, expires_at,
                        created_by, updated_by
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        token_id,
                        user_id,
                        family_id,
                        token_hash,
                        expires_at,
                        user_id,
                        user_id,
                    ),
                )
        return token_id

    def rotate_refresh_token(
        self,
        connection: Connection,
        *,
        old_token_hash: str,
        new_token_hash: str,
        new_expires_at: datetime,
    ) -> tuple[UUID, str]:
        now = datetime.now(UTC)
        new_token_id = uuid4()

        revoke_family: tuple[UUID, UUID] | None = None
        expire_token: tuple[UUID, UUID] | None = None

        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT rt.id, rt.user_id, rt.family_id, rt.expires_at,
                           rt.revoked_at, u.email
                    FROM refresh_tokens rt
                    JOIN users u ON u.id = rt.user_id
                    WHERE rt.token_hash = %s
                    FOR UPDATE
                    """,
                    (old_token_hash,),
                )
                row = cursor.fetchone()
                if row is None:
                    raise UnauthorizedError("Invalid refresh token.")

                old_id, user_id, family_id, expires_at, revoked_at, email = row

                if revoked_at is not None:
                    revoke_family = (user_id, family_id)
                elif expires_at <= now:
                    expire_token = (user_id, old_id)
                else:
                    cursor.execute(
                        """
                        INSERT INTO refresh_tokens (
                            id, user_id, family_id, token_hash, expires_at,
                            created_by, updated_by
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            new_token_id,
                            user_id,
                            family_id,
                            new_token_hash,
                            new_expires_at,
                            user_id,
                            user_id,
                        ),
                    )

                    cursor.execute(
                        """
                        UPDATE refresh_tokens
                        SET revoked_at = %s,
                            replaced_by_id = %s,
                            updated_at = %s,
                            updated_by = %s
                        WHERE id = %s
                        """,
                        (now, new_token_id, now, user_id, old_id),
                    )

        if revoke_family is not None:
            uid, fid = revoke_family
            with connection.transaction():
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE refresh_tokens
                        SET revoked_at = COALESCE(revoked_at, %s),
                            updated_at = %s,
                            updated_by = %s
                        WHERE family_id = %s
                        """,
                        (now, now, uid, fid),
                    )
            raise UnauthorizedError("Refresh token reuse detected.")

        if expire_token is not None:
            uid, tid = expire_token
            with connection.transaction():
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE refresh_tokens
                        SET revoked_at = %s, updated_at = %s, updated_by = %s
                        WHERE id = %s
                        """,
                        (now, now, uid, tid),
                    )
            raise UnauthorizedError("Refresh token has expired.")

        return user_id, email

    def revoke_refresh_token(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        token_hash: str,
    ) -> None:
        now = datetime.now(UTC)
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE refresh_tokens
                    SET revoked_at = COALESCE(revoked_at, %s),
                        updated_at = %s,
                        updated_by = %s
                    WHERE user_id = %s AND token_hash = %s
                    """,
                    (now, now, user_id, user_id, token_hash),
                )

    def revoke_all_user_refresh_tokens(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> None:
        now = datetime.now(UTC)
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE refresh_tokens
                    SET revoked_at = COALESCE(revoked_at, %s),
                        updated_at = %s,
                        updated_by = %s
                    WHERE user_id = %s AND revoked_at IS NULL
                    """,
                    (now, now, user_id, user_id),
                )

    def create_password_reset_token(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> UUID:
        token_id = uuid4()
        now = datetime.now(UTC)
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE password_reset_tokens
                    SET used_at = COALESCE(used_at, %s),
                        updated_at = %s,
                        updated_by = %s
                    WHERE user_id = %s AND used_at IS NULL
                    """,
                    (now, now, user_id, user_id),
                )
                cursor.execute(
                    """
                    INSERT INTO password_reset_tokens (
                        id, user_id, token_hash, expires_at,
                        created_by, updated_by
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (token_id, user_id, token_hash, expires_at, user_id, user_id),
                )
        return token_id

    def reset_password_with_token(
        self,
        connection: Connection,
        *,
        token_hash: str,
        new_password_hash: str,
    ) -> UUID:
        now = datetime.now(UTC)
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, user_id, expires_at, used_at
                    FROM password_reset_tokens
                    WHERE token_hash = %s
                    FOR UPDATE
                    """,
                    (token_hash,),
                )
                row = cursor.fetchone()
                if row is None:
                    raise InvalidResetTokenError()

                reset_id, user_id, expires_at, used_at = row
                if used_at is not None or expires_at <= now:
                    raise InvalidResetTokenError()

                cursor.execute(
                    """
                    UPDATE users
                    SET password_hash = %s,
                        updated_at = %s,
                        updated_by = %s
                    WHERE id = %s
                    """,
                    (new_password_hash, now, user_id, user_id),
                )

                cursor.execute(
                    """
                    UPDATE password_reset_tokens
                    SET used_at = %s,
                        updated_at = %s,
                        updated_by = %s
                    WHERE id = %s
                    """,
                    (now, now, user_id, reset_id),
                )

                cursor.execute(
                    """
                    UPDATE refresh_tokens
                    SET revoked_at = COALESCE(revoked_at, %s),
                        updated_at = %s,
                        updated_by = %s
                    WHERE user_id = %s AND revoked_at IS NULL
                    """,
                    (now, now, user_id, user_id),
                )

        return user_id
