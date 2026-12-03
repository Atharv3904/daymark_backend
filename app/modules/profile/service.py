from uuid import UUID, uuid4

from psycopg import Connection, OperationalError
from psycopg_pool import PoolTimeout

from app.core.config import settings
from app.core.exceptions import (
    DatabaseUnavailableError,
    InvalidUploadError,
    ProfileNotFoundError,
)
from app.core.storage import StorageService, SupabaseStorageService
from app.modules.profile.repository import ProfileRepository
from app.modules.profile.schemas import (
    ProfileResponse,
    ProfileSettingsResponse,
    UpdateProfileRequest,
    UpdateProfileSettingsRequest,
)

_IMAGE_EXTENSIONS: dict[str, str] = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}


def _detect_image_mime(content: bytes) -> str | None:
    if len(content) >= 3 and content[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if len(content) >= 8 and content[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if (
        len(content) >= 12
        and content[:4] == b"RIFF"
        and content[8:12] == b"WEBP"
    ):
        return "image/webp"
    return None


class ProfileService:
    def __init__(
        self,
        repository: ProfileRepository | None = None,
        storage_service: StorageService | None = None,
    ) -> None:
        self._repository = repository or ProfileRepository()
        self._storage = storage_service or SupabaseStorageService()

    def get_profile(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> ProfileResponse:
        try:
            row = self._repository.get_profile_by_user_id(
                connection,
                user_id=user_id,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if row is None:
            raise ProfileNotFoundError()
        return self._to_profile_response(row)

    def update_profile(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        payload: UpdateProfileRequest,
    ) -> ProfileResponse:
        fields = payload.model_dump(exclude_unset=True)
        try:
            row = self._repository.update_profile_fields(
                connection,
                user_id=user_id,
                fields=fields,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if row is None:
            raise ProfileNotFoundError()
        return self._to_profile_response(row)

    def upload_photo(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        content: bytes,
        content_type: str | None,
    ) -> ProfileResponse:
        if not content:
            raise InvalidUploadError("Image file cannot be empty.")
        if len(content) > settings.profile_photo_max_bytes:
            raise InvalidUploadError("Profile photo must be 5 MB or smaller.")

        detected_mime = _detect_image_mime(content)
        if detected_mime is None:
            raise InvalidUploadError(
                "Unsupported or invalid image. Allowed formats: JPEG, PNG, WebP."
            )
        if content_type and content_type.lower() not in _IMAGE_EXTENSIONS:
            raise InvalidUploadError(
                "Unsupported image content type. Allowed: JPEG, PNG, WebP."
            )

        try:
            existing = self._repository.get_profile_by_user_id(
                connection,
                user_id=user_id,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if existing is None:
            raise ProfileNotFoundError()

        old_path: str | None = existing[3]
        ext = _IMAGE_EXTENSIONS[detected_mime]
        new_path = f"{user_id}/avatar_{uuid4().hex}.{ext}"

        photo_url = self._storage.upload_profile_photo(
            object_path=new_path,
            content=content,
            content_type=detected_mime,
        )

        try:
            updated = self._repository.update_photo_path(
                connection,
                user_id=user_id,
                photo_path=new_path,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if updated is None:
            raise ProfileNotFoundError()

        if old_path and old_path != new_path:
            try:
                self._storage.delete_profile_photo(object_path=old_path)
            except Exception:
                pass

        return self._to_profile_response(updated, resolved_url=photo_url)

    def delete_photo(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> ProfileResponse:
        try:
            existing = self._repository.get_profile_by_user_id(
                connection,
                user_id=user_id,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if existing is None:
            raise ProfileNotFoundError()

        old_path: str | None = existing[3]
        if old_path:
            self._storage.delete_profile_photo(object_path=old_path)

        try:
            updated = self._repository.update_photo_path(
                connection,
                user_id=user_id,
                photo_path=None,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if updated is None:
            raise ProfileNotFoundError()
        return self._to_profile_response(updated, resolved_url=None)

    def get_settings(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> ProfileSettingsResponse:
        try:
            row = self._repository.get_settings_by_user_id(
                connection,
                user_id=user_id,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if row is None:
            raise ProfileNotFoundError()
        return self._to_settings_response(row)

    def update_settings(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        payload: UpdateProfileSettingsRequest,
    ) -> ProfileSettingsResponse:
        fields = payload.model_dump(exclude_unset=True)
        try:
            row = self._repository.update_settings_fields(
                connection,
                user_id=user_id,
                fields=fields,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if row is None:
            raise ProfileNotFoundError()
        return self._to_settings_response(row)

    def _to_profile_response(
        self,
        row: tuple,
        *,
        resolved_url: str | None = None,
    ) -> ProfileResponse:
        photo_path: str | None = row[3]
        photo_url = (
            resolved_url
            if resolved_url is not None
            else (
                self._storage.get_public_url(object_path=photo_path)
                if photo_path
                else None
            )
        )
        return ProfileResponse(
            user_id=row[0],
            email=row[1],
            full_name=row[2],
            profile_photo_url=photo_url,
            timezone=row[4],
            theme_preference=row[5],
            created_at=row[6],
            updated_at=row[7],
        )

    @staticmethod
    def _to_settings_response(row: tuple) -> ProfileSettingsResponse:
        reminder_time = row[4].strftime("%H:%M") if row[4] is not None else None
        return ProfileSettingsResponse(
            timezone=row[0],
            theme_preference=row[1],
            global_notifications_enabled=row[2],
            daily_reminder_enabled=row[3],
            daily_reminder_time=reminder_time,
            updated_at=row[5],
        )
