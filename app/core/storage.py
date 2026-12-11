import logging
import ssl
import threading
import time
from collections.abc import Callable
from typing import Protocol, TypeVar

import httpx
from supabase import Client, create_client
from supabase.lib.client_options import SyncClientOptions

from app.core.config import settings
from app.core.exceptions import StorageUnavailableError

logger = logging.getLogger(__name__)

_T = TypeVar("_T")

_STORAGE_TIMEOUT = httpx.Timeout(connect=10.0, read=30.0, write=30.0, pool=10.0)
_STORAGE_LIMITS = httpx.Limits(
    max_connections=20,
    max_keepalive_connections=10,
    keepalive_expiry=30.0,
)
_TRANSIENT_EXCEPTIONS = (
    httpx.TransportError,
    httpx.TimeoutException,
    ssl.SSLError,
    OSError,
)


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

    def create_signed_url(
        self,
        *,
        object_path: str,
        expires_in: int = 3600,
    ) -> str | None: ...


class SupabaseStorageService:
    """Supabase Storage implementation with HTTP/1.1 pooling and transient retry."""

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
        self._external_client = client is not None
        self._client = client
        self._http_client: httpx.Client | None = None
        self._lock = threading.Lock()

    def _build_http_client(self) -> httpx.Client:
        # Force HTTP/1.1 to avoid intermittent Cloudflare/OpenSSL HTTP/2 stream resets.
        return httpx.Client(
            http2=False,
            verify=True,
            timeout=_STORAGE_TIMEOUT,
            limits=_STORAGE_LIMITS,
            follow_redirects=True,
        )

    def _get_client(self) -> Client:
        with self._lock:
            if self._client is not None:
                return self._client
            if not self._url or not self._key:
                logger.error(
                    "Supabase Storage is not configured (missing URL or key)."
                )
                raise StorageUnavailableError()
            http_client = self._build_http_client()
            options = SyncClientOptions(
                httpx_client=http_client,
                storage_client_timeout=30,
            )
            self._http_client = http_client
            self._client = create_client(self._url, self._key, options=options)
            return self._client

    def _reset_managed_client(self) -> None:
        if self._external_client:
            return
        with self._lock:
            http_client = self._http_client
            self._http_client = None
            self._client = None
        if http_client is not None:
            try:
                http_client.close()
            except Exception:
                logger.debug("Failed to close Supabase HTTPX client cleanly")

    def close(self) -> None:
        self._reset_managed_client()

    def _execute_with_retry(self, operation: str, fn: Callable[[], _T]) -> _T:
        last_exc: Exception | None = None
        for attempt in range(2):
            try:
                return fn()
            except StorageUnavailableError:
                raise
            except _TRANSIENT_EXCEPTIONS as exc:
                last_exc = exc
                logger.warning(
                    "Transient Supabase storage %s failure (attempt %d/2): %s",
                    operation,
                    attempt + 1,
                    type(exc).__name__,
                )
                self._reset_managed_client()
                if attempt == 0:
                    time.sleep(0.25)
                    continue
                raise StorageUnavailableError() from exc
            except Exception as exc:
                logger.exception("Supabase storage %s failed", operation)
                raise StorageUnavailableError() from exc

        raise StorageUnavailableError() from last_exc

    def upload_profile_photo(
        self,
        *,
        object_path: str,
        content: bytes,
        content_type: str,
    ) -> str:
        def _upload() -> str:
            bucket_api = self._get_client().storage.from_(self._bucket)
            bucket_api.upload(
                path=object_path,
                file=content,
                file_options={
                    "content-type": content_type,
                    "upsert": "true",
                },
            )
            return object_path

        return self._execute_with_retry("upload", _upload)

    def delete_profile_photo(self, *, object_path: str) -> None:
        def _delete() -> None:
            bucket_api = self._get_client().storage.from_(self._bucket)
            bucket_api.remove([object_path])

        self._execute_with_retry("delete", _delete)

    def create_signed_url(
        self,
        *,
        object_path: str,
        expires_in: int = 3600,
    ) -> str | None:
        if not object_path:
            return None
        if not self._url and not self._external_client:
            return None
        try:
            def _sign() -> object:
                return (
                    self._get_client()
                    .storage.from_(self._bucket)
                    .create_signed_url(object_path, expires_in)
                )

            res = self._execute_with_retry("create_signed_url", _sign)
            if isinstance(res, dict):
                return res.get("signedURL") or res.get("signedUrl")
            if isinstance(res, str):
                return res
            return None
        except Exception:
            logger.exception(
                "Supabase signed URL generation failed for %s",
                object_path,
            )
            return None


_shared_storage_service: SupabaseStorageService | None = None
_shared_storage_lock = threading.Lock()


def get_shared_storage_service() -> SupabaseStorageService:
    global _shared_storage_service
    with _shared_storage_lock:
        if _shared_storage_service is None:
            _shared_storage_service = SupabaseStorageService()
        return _shared_storage_service


def close_shared_storage_service() -> None:
    global _shared_storage_service
    with _shared_storage_lock:
        service = _shared_storage_service
        _shared_storage_service = None
    if service is not None:
        service.close()
