import logging
from typing import Protocol

from supabase import Client, create_client

from app.core.config import settings
from app.core.exceptions import StorageUnavailableError

logger = logging.getLogger(__name__)


class StorageService(Protocol):
    """Abstract storage contract for profile photo management."""

    def upload_profile_photo(
        self,
        *,
        object_path: str,
        content: bytes,
        content_type: str,
    ) -> str: ...

    def delete_profile_photo(self, *, object_path: str) -> None: ...

    def get_public_url(self, *, object_path: str) -> str | None: ...


class SupabaseStorageService:
    """Supabase Storage implementation using the official Supabase Python SDK."""

    def __init__(
        self,
        *,
        supabase_url: str | None = None,
        secret_key: str | None = None,
        bucket: str | None = None,
        client: Client | None = None,
    ) -> None:
        self._url = settings.supabase_url if supabase_url is None else supabase_url
        self._key = (
            settings.supabase_secret_key if secret_key is None else secret_key
        )
        self._bucket = (
            settings.supabase_storage_bucket if bucket is None else bucket
        )
        self._client = client

    def _get_client(self) -> Client:
        if self._client is not None:
            return self._client
        if not self._url or not self._key:
            logger.error("Supabase Storage is not configured (missing URL or key).")
            raise StorageUnavailableError()
        self._client = create_client(self._url, self._key)
        return self._client

    def upload_profile_photo(
        self,
        *,
        object_path: str,
        content: bytes,
        content_type: str,
    ) -> str:
        try:
            bucket_api = self._get_client().storage.from_(self._bucket)
            bucket_api.upload(
                path=object_path,
                file=content,
                file_options={
                    "content-type": content_type,
                    "upsert": "true",
                },
            )
            return bucket_api.get_public_url(object_path)
        except StorageUnavailableError:
            raise
        except Exception as exc:
            logger.error("Supabase photo upload failed: %s", type(exc).__name__)
            raise StorageUnavailableError() from exc

    def delete_profile_photo(self, *, object_path: str) -> None:
        try:
            bucket_api = self._get_client().storage.from_(self._bucket)
            bucket_api.remove([object_path])
        except StorageUnavailableError:
            raise
        except Exception as exc:
            logger.error("Supabase photo delete failed: %s", type(exc).__name__)
            raise StorageUnavailableError() from exc

    def get_public_url(self, *, object_path: str) -> str | None:
        if not object_path:
            return None
        if not self._url and self._client is None:
            return None
        try:
            return self._get_client().storage.from_(self._bucket).get_public_url(
                object_path
            )
        except Exception:
            return None
