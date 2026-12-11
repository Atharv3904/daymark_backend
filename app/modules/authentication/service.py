import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from psycopg import Connection, OperationalError
from psycopg_pool import PoolTimeout

from app.core.config import settings
from app.core.email import (
    EmailService,
    ResendEmailService,
    build_password_reset_url,
)
from app.core.exceptions import (
    DatabaseUnavailableError,
    InvalidCredentialsError,
    UnauthorizedError,
)
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.core.storage import StorageService, SupabaseStorageService
from app.modules.authentication.repository import AuthRepository
from app.modules.authentication.schemas import (
    AuthSessionResponse,
    ChangePasswordRequest,
    DeleteAccountRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UserResponse,
)

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(
        self,
        repository: AuthRepository | None = None,
        email_service: EmailService | None = None,
        storage_service: StorageService | None = None,
    ) -> None:
        self._repository = repository or AuthRepository()
        self._email_service = email_service or ResendEmailService()
        self._storage_service = storage_service or SupabaseStorageService()

    def register(
        self,
        connection: Connection,
        payload: RegisterRequest,
    ) -> AuthSessionResponse:
        password_hash = hash_password(payload.password)
        raw_refresh = generate_opaque_token()
        refresh_expires = datetime.now(UTC) + timedelta(
            days=settings.refresh_token_expire_days
        )
        try:
            user_id, email = self._repository.create_user_and_profile(
                connection,
                email=str(payload.email),
                password_hash=password_hash,
            )
            self._repository.create_refresh_token(
                connection,
                user_id=user_id,
                family_id=uuid4(),
                token_hash=hash_token(raw_refresh),
                expires_at=refresh_expires,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        return AuthSessionResponse(
            user_id=user_id,
            email=email,
            access_token=create_access_token(user_id),
            refresh_token=raw_refresh,
            email_verified=True,
        )

    def login(
        self,
        connection: Connection,
        payload: LoginRequest,
    ) -> AuthSessionResponse:
        try:
            user = self._repository.get_user_by_email(
                connection,
                email=str(payload.email),
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if user is None or not verify_password(payload.password, user[2]):
            raise InvalidCredentialsError()

        user_id, email, _ = user
        raw_refresh = generate_opaque_token()
        refresh_expires = datetime.now(UTC) + timedelta(
            days=settings.refresh_token_expire_days
        )
        try:
            self._repository.create_refresh_token(
                connection,
                user_id=user_id,
                family_id=uuid4(),
                token_hash=hash_token(raw_refresh),
                expires_at=refresh_expires,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        return AuthSessionResponse(
            user_id=user_id,
            email=email,
            access_token=create_access_token(user_id),
            refresh_token=raw_refresh,
            email_verified=True,
        )

    def refresh(
        self,
        connection: Connection,
        payload: RefreshRequest,
    ) -> AuthSessionResponse:
        new_raw_refresh = generate_opaque_token()
        new_expires = datetime.now(UTC) + timedelta(
            days=settings.refresh_token_expire_days
        )
        try:
            user_id, email = self._repository.rotate_refresh_token(
                connection,
                old_token_hash=hash_token(payload.refresh_token),
                new_token_hash=hash_token(new_raw_refresh),
                new_expires_at=new_expires,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        return AuthSessionResponse(
            user_id=user_id,
            email=email,
            access_token=create_access_token(user_id),
            refresh_token=new_raw_refresh,
            email_verified=True,
        )

    def logout(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        payload: LogoutRequest,
    ) -> MessageResponse:
        is_global = bool(payload.global_logout or payload.global_)
        try:
            if is_global or not payload.refresh_token:
                self._repository.revoke_all_user_refresh_tokens(
                    connection,
                    user_id=user_id,
                )
            else:
                self._repository.revoke_refresh_token(
                    connection,
                    user_id=user_id,
                    token_hash=hash_token(payload.refresh_token),
                )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        return MessageResponse(message="Signed out successfully.")

    def get_me(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> UserResponse:
        try:
            user = self._repository.get_user_by_id(connection, user_id=user_id)
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if user is None:
            raise UnauthorizedError("Account no longer exists.")

        return UserResponse(user_id=user[0], email=user[1])

    def forgot_password(
        self,
        connection: Connection,
        payload: ForgotPasswordRequest,
    ) -> MessageResponse:
        try:
            user = self._repository.get_user_by_email(
                connection,
                email=str(payload.email),
            )
            if user is not None:
                raw_reset = generate_opaque_token()
                expires_at = datetime.now(UTC) + timedelta(
                    minutes=settings.password_reset_token_expire_minutes
                )
                self._repository.create_password_reset_token(
                    connection,
                    user_id=user[0],
                    token_hash=hash_token(raw_reset),
                    expires_at=expires_at,
                )
                reset_url = build_password_reset_url(
                    settings.password_reset_url_base,
                    raw_reset,
                )
                self._email_service.send_password_reset_email(
                    to_email=user[1],
                    reset_url=reset_url,
                    expires_in_minutes=settings.password_reset_token_expire_minutes,
                )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        return MessageResponse(
            message="If an account exists for that email, password reset instructions have been sent."
        )

    def reset_password(
        self,
        connection: Connection,
        payload: ResetPasswordRequest,
    ) -> MessageResponse:
        new_hash = hash_password(payload.new_password)
        try:
            self._repository.reset_password_with_token(
                connection,
                token_hash=hash_token(payload.token),
                new_password_hash=new_hash,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        return MessageResponse(message="Password updated successfully.")

    def change_password(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        payload: ChangePasswordRequest,
    ) -> MessageResponse:
        try:
            user = self._repository.get_user_credentials_by_id(
                connection,
                user_id=user_id,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if user is None:
            raise UnauthorizedError("Account no longer exists.")

        if not verify_password(payload.current_password, user[2]):
            raise InvalidCredentialsError("Current password is incorrect.")

        new_hash = hash_password(payload.new_password)
        try:
            self._repository.update_password_and_revoke_tokens(
                connection,
                user_id=user_id,
                new_password_hash=new_hash,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        return MessageResponse(message="Password updated successfully.")

    def delete_account(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        payload: DeleteAccountRequest,
    ) -> MessageResponse:
        try:
            user = self._repository.get_user_credentials_by_id(
                connection,
                user_id=user_id,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if user is None:
            raise UnauthorizedError("Account no longer exists.")

        if not verify_password(payload.password, user[2]):
            raise InvalidCredentialsError("Password is incorrect.")

        try:
            photo_path = self._repository.delete_user_account(
                connection,
                user_id=user_id,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if photo_path:
            try:
                self._storage_service.delete_profile_photo(object_path=photo_path)
            except Exception:
                logger.warning(
                    "Failed to delete profile photo during account deletion for user %s",
                    user_id,
                )

        return MessageResponse(message="Account deleted successfully.")
