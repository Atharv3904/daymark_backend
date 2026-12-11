from fastapi.testclient import TestClient

from psycopg_pool import PoolTimeout

from app.core.exceptions import StorageUnavailableError
from app.modules.profile.repository import ProfileRepository
from app.modules.profile.router import get_profile_service
from app.modules.profile.service import ProfileService


class _FakeStorageService:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.deleted_paths: list[str] = []
        self.signed_url_calls: list[tuple[str, int]] = []
        self.fail_on_upload = False

    def upload_profile_photo(
        self,
        *,
        object_path: str,
        content: bytes,
        content_type: str,
    ) -> str:
        if self.fail_on_upload:
            raise StorageUnavailableError()
        self.files[object_path] = content
        return object_path

    def delete_profile_photo(self, *, object_path: str) -> None:
        self.deleted_paths.append(object_path)
        self.files.pop(object_path, None)

    def create_signed_url(
        self,
        *,
        object_path: str,
        expires_in: int = 3600,
    ) -> str | None:
        self.signed_url_calls.append((object_path, expires_in))
        if object_path in self.files:
            return f"https://storage.example.test/sign/{object_path}?token=signed-{expires_in}"
        return None


def _register_user(client: TestClient, email: str) -> tuple[str, dict[str, str]]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123"},
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return res.json()["user_id"], {"Authorization": f"Bearer {token}"}


def test_profile_requires_authentication(client: TestClient) -> None:
    assert client.get("/api/v1/profile").status_code == 401
    assert client.patch("/api/v1/profile", json={"full_name": "A"}).status_code == 401
    assert client.get("/api/v1/profile/settings").status_code == 401
    assert (
        client.patch(
            "/api/v1/profile/settings", json={"theme_preference": "dark"}
        ).status_code
        == 401
    )


def test_profile_get_and_patch_preserves_fields_and_validates_timezone(
    client: TestClient,
) -> None:
    user_id, headers = _register_user(client, "prof@example.com")

    get_res = client.get("/api/v1/profile", headers=headers)
    assert get_res.status_code == 200
    body = get_res.json()
    assert body["user_id"] == user_id
    assert body["email"] == "prof@example.com"
    assert body["full_name"] is None
    assert body["timezone"] == "Asia/Kolkata"
    assert body["theme_preference"] == "system"

    patch_name = client.patch(
        "/api/v1/profile",
        headers=headers,
        json={"full_name": "  Atharv Kulkarni  "},
    )
    assert patch_name.status_code == 200
    assert patch_name.json()["full_name"] == "Atharv Kulkarni"
    assert patch_name.json()["timezone"] == "Asia/Kolkata"

    patch_tz = client.patch(
        "/api/v1/profile",
        headers=headers,
        json={"timezone": "America/New_York"},
    )
    assert patch_tz.status_code == 200
    assert patch_tz.json()["full_name"] == "Atharv Kulkarni"
    assert patch_tz.json()["timezone"] == "America/New_York"

    bad_tz = client.patch(
        "/api/v1/profile",
        headers=headers,
        json={"timezone": "Mars/Olympus"},
    )
    assert bad_tz.status_code == 422


def test_profile_settings_defaults_patch_and_validation(client: TestClient) -> None:
    _, headers = _register_user(client, "settings@example.com")

    get_res = client.get("/api/v1/profile/settings", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["timezone"] == "Asia/Kolkata"
    assert get_res.json()["theme_preference"] == "system"
    assert get_res.json()["global_notifications_enabled"] is True
    assert get_res.json()["daily_reminder_enabled"] is False
    assert get_res.json()["daily_reminder_time"] is None

    patch_res = client.patch(
        "/api/v1/profile/settings",
        headers=headers,
        json={
            "theme_preference": "dark",
            "global_notifications_enabled": False,
            "daily_reminder_enabled": True,
            "daily_reminder_time": "08:30",
        },
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["theme_preference"] == "dark"
    assert patch_res.json()["global_notifications_enabled"] is False
    assert patch_res.json()["daily_reminder_enabled"] is True
    assert patch_res.json()["daily_reminder_time"] == "08:30"

    # Partial PATCH preserves other settings.
    patch_theme_only = client.patch(
        "/api/v1/profile/settings",
        headers=headers,
        json={"theme_preference": "light"},
    )
    assert patch_theme_only.status_code == 200
    assert patch_theme_only.json()["theme_preference"] == "light"
    assert patch_theme_only.json()["daily_reminder_enabled"] is True
    assert patch_theme_only.json()["daily_reminder_time"] == "08:30"

    bad_theme = client.patch(
        "/api/v1/profile/settings",
        headers=headers,
        json={"theme_preference": "neon"},
    )
    assert bad_theme.status_code == 422

    bad_time = client.patch(
        "/api/v1/profile/settings",
        headers=headers,
        json={"daily_reminder_time": "25:99"},
    )
    assert bad_time.status_code == 422


def test_profile_photo_upload_replace_delete_and_validation(
    client: TestClient,
) -> None:
    fake_storage = _FakeStorageService()
    client.app.dependency_overrides[get_profile_service] = lambda: ProfileService(
        storage_service=fake_storage
    )
    try:
        _, headers = _register_user(client, "photo@example.com")

        # Invalid content rejected.
        bad_file = client.post(
            "/api/v1/profile/photo",
            headers=headers,
            files={"file": ("evil.txt", b"not an image", "text/plain")},
        )
        assert bad_file.status_code == 400

        # Valid PNG upload.
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
        up1 = client.post(
            "/api/v1/profile/photo",
            headers=headers,
            files={"file": ("avatar.png", png_bytes, "image/png")},
        )
        assert up1.status_code == 200
        url1 = up1.json()["profile_photo_url"]
        assert url1 and url1.startswith("https://storage.example.test/sign/")
        assert "token=signed-" in url1
        assert len(fake_storage.files) == 1

        # GET /profile and PATCH /profile return fresh signed URLs.
        get_res = client.get("/api/v1/profile", headers=headers)
        assert get_res.status_code == 200
        assert get_res.json()["profile_photo_url"] == url1

        patch_res = client.patch(
            "/api/v1/profile",
            headers=headers,
            json={"full_name": "Photo User"},
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["profile_photo_url"] == url1

        # Replace with JPEG deletes old file.
        jpg_bytes = b"\xff\xd8\xff\xe0" + b"\x00" * 32
        up2 = client.post(
            "/api/v1/profile/photo",
            headers=headers,
            files={"file": ("avatar.jpg", jpg_bytes, "image/jpeg")},
        )
        assert up2.status_code == 200
        url2 = up2.json()["profile_photo_url"]
        assert url2 != url1
        assert len(fake_storage.deleted_paths) == 1
        assert len(fake_storage.files) == 1

        # Oversized (> 5 MB) rejected.
        big_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * (5 * 1024 * 1024 + 10)
        too_big = client.post(
            "/api/v1/profile/photo",
            headers=headers,
            files={"file": ("big.png", big_bytes, "image/png")},
        )
        assert too_big.status_code == 400

        # Delete photo.
        deleted = client.delete("/api/v1/profile/photo", headers=headers)
        assert deleted.status_code == 200
        assert deleted.json()["profile_photo_url"] is None
        assert len(fake_storage.files) == 0
    finally:
        client.app.dependency_overrides.pop(get_profile_service, None)


def test_profile_user_isolation(client: TestClient) -> None:
    user_a_id, headers_a = _register_user(client, "usera@example.com")
    user_b_id, headers_b = _register_user(client, "userb@example.com")

    client.patch("/api/v1/profile", headers=headers_a, json={"full_name": "Alice"})
    client.patch("/api/v1/profile", headers=headers_b, json={"full_name": "Bob"})

    # Attempting to pass another user_id in body cannot override authenticated owner.
    res_a = client.patch(
        "/api/v1/profile",
        headers=headers_a,
        json={"user_id": user_b_id, "full_name": "Alice Updated"},
    )
    assert res_a.status_code == 200
    assert res_a.json()["user_id"] == user_a_id

    res_b = client.get("/api/v1/profile", headers=headers_b)
    assert res_b.status_code == 200
    assert res_b.json()["full_name"] == "Bob"


def test_profile_photo_rollback_on_db_failure(client: TestClient) -> None:
    fake_storage = _FakeStorageService()

    class _FailingPhotoRepo(ProfileRepository):
        def update_photo_path(self, connection, *, user_id, photo_path):
            raise PoolTimeout("db down")

    # First upload succeeds with normal repo so an existing photo is present.
    client.app.dependency_overrides[get_profile_service] = lambda: ProfileService(
        storage_service=fake_storage
    )
    try:
        _, headers = _register_user(client, "rollback@example.com")
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
        up1 = client.post(
            "/api/v1/profile/photo",
            headers=headers,
            files={"file": ("avatar.png", png_bytes, "image/png")},
        )
        assert up1.status_code == 200
        existing_keys = set(fake_storage.files.keys())
        assert len(existing_keys) == 1

        # Now swap in failing repo and upload replacement; new object must be rolled back
        # and old object must remain intact.
        client.app.dependency_overrides[get_profile_service] = lambda: ProfileService(
            repository=_FailingPhotoRepo(),
            storage_service=fake_storage,
        )
        jpg_bytes = b"\xff\xd8\xff\xe0" + b"\x00" * 32
        fail_res = client.post(
            "/api/v1/profile/photo",
            headers=headers,
            files={"file": ("avatar.jpg", jpg_bytes, "image/jpeg")},
        )
        assert fail_res.status_code == 503
        assert set(fake_storage.files.keys()) == existing_keys
        assert len(fake_storage.deleted_paths) == 1
        assert fake_storage.deleted_paths[0] not in existing_keys
    finally:
        client.app.dependency_overrides.pop(get_profile_service, None)


def test_profile_daily_reminder_defaults_to_0900_when_enabled_with_null_time(
    client: TestClient,
) -> None:
    _, headers = _register_user(client, "reminder@example.com")

    # Enabling daily reminder when both request and stored time are null defaults to 09:00.
    res = client.patch(
        "/api/v1/profile/settings",
        headers=headers,
        json={"daily_reminder_enabled": True},
    )
    assert res.status_code == 200
    assert res.json()["daily_reminder_enabled"] is True
    assert res.json()["daily_reminder_time"] == "09:00"

    # Setting a custom time, disabling, then re-enabling without passing time preserves 07:45.
    client.patch(
        "/api/v1/profile/settings",
        headers=headers,
        json={"daily_reminder_enabled": False, "daily_reminder_time": "07:45"},
    )
    re_enable = client.patch(
        "/api/v1/profile/settings",
        headers=headers,
        json={"daily_reminder_enabled": True},
    )
    assert re_enable.status_code == 200
    assert re_enable.json()["daily_reminder_time"] == "07:45"


def test_supabase_storage_uses_http1_and_retries_transient_transport_errors() -> None:
    import httpx
    import pytest

    from app.core.exceptions import StorageUnavailableError
    from app.core.storage import (
        SupabaseStorageService,
        close_shared_storage_service,
        get_shared_storage_service,
    )

    svc = SupabaseStorageService(
        supabase_url="https://example.supabase.co",
        secret_key="test-key",
        bucket="profile-photos",
    )
    http_client = svc._build_http_client()
    try:
        assert http_client._transport._pool._http2 is False
    finally:
        http_client.close()

    # Transient transport error on first attempt succeeds on retry.
    attempts = {"upload": 0, "remove": 0}

    class _FakeBucket:
        def upload(self, *, path, file, file_options):
            attempts["upload"] += 1
            if attempts["upload"] == 1:
                raise httpx.RemoteProtocolError("Server disconnected without sending a response.")
            return path

        def remove(self, paths):
            attempts["remove"] += 1
            if attempts["remove"] == 1:
                raise httpx.ReadTimeout("timed out")
            return paths

        def create_signed_url(self, object_path, expires_in):
            return {"signedURL": f"https://example.supabase.co/signed/{object_path}"}

    class _FakeStorageRoot:
        def from_(self, bucket):
            return _FakeBucket()

    class _FakeClient:
        storage = _FakeStorageRoot()

    retry_svc = SupabaseStorageService(
        supabase_url="https://example.supabase.co",
        secret_key="test-key",
        bucket="profile-photos",
        client=_FakeClient(),  # type: ignore[arg-type]
    )
    assert (
        retry_svc.upload_profile_photo(
            object_path="u/a.png",
            content=b"png",
            content_type="image/png",
        )
        == "u/a.png"
    )
    assert attempts["upload"] == 2

    retry_svc.delete_profile_photo(object_path="u/a.png")
    assert attempts["remove"] == 2

    # Persistent transport failure raises StorageUnavailableError.
    class _AlwaysFailBucket:
        def upload(self, *, path, file, file_options):
            raise httpx.RemoteProtocolError("persistent reset")

    class _AlwaysFailRoot:
        def from_(self, bucket):
            return _AlwaysFailBucket()

    class _AlwaysFailClient:
        storage = _AlwaysFailRoot()

    fail_svc = SupabaseStorageService(
        supabase_url="https://example.supabase.co",
        secret_key="test-key",
        bucket="profile-photos",
        client=_AlwaysFailClient(),  # type: ignore[arg-type]
    )
    with pytest.raises(StorageUnavailableError):
        fail_svc.upload_profile_photo(
            object_path="u/a.png",
            content=b"png",
            content_type="image/png",
        )

    # Shared storage service is reused and closed cleanly.
    s1 = get_shared_storage_service()
    s2 = get_shared_storage_service()
    assert s1 is s2
    close_shared_storage_service()


def test_profile_delete_photo_clears_db_before_storage_cleanup(
    client: TestClient,
) -> None:
    fake_storage = _FakeStorageService()
    client.app.dependency_overrides[get_profile_service] = lambda: ProfileService(
        storage_service=fake_storage
    )
    try:
        _, headers = _register_user(client, "delorder@example.com")
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
        up = client.post(
            "/api/v1/profile/photo",
            headers=headers,
            files={"file": ("avatar.png", png_bytes, "image/png")},
        )
        assert up.status_code == 200

        # Simulate storage delete failing during delete_photo: DB must still be cleared.
        def _failing_delete(*, object_path: str) -> None:
            raise RuntimeError("transient storage failure")

        fake_storage.delete_profile_photo = _failing_delete  # type: ignore[method-assign]
        del_res = client.delete("/api/v1/profile/photo", headers=headers)
        assert del_res.status_code == 200
        assert del_res.json()["profile_photo_url"] is None

        get_res = client.get("/api/v1/profile", headers=headers)
        assert get_res.status_code == 200
        assert get_res.json()["profile_photo_url"] is None
    finally:
        client.app.dependency_overrides.pop(get_profile_service, None)


def test_profile_photo_accepts_octet_stream_and_image_jpg_when_magic_bytes_valid(
    client: TestClient,
) -> None:
    fake_storage = _FakeStorageService()
    client.app.dependency_overrides[get_profile_service] = lambda: ProfileService(
        storage_service=fake_storage
    )
    try:
        _, headers = _register_user(client, "ct@example.com")

        # Dio / mobile multipart clients may default to application/octet-stream.
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
        res_octet = client.post(
            "/api/v1/profile/photo",
            headers=headers,
            files={"file": ("avatar.png", png_bytes, "application/octet-stream")},
        )
        assert res_octet.status_code == 200
        assert res_octet.json()["profile_photo_url"] is not None

        # image/jpg alias with valid JPEG magic bytes is also accepted.
        jpg_bytes = b"\xff\xd8\xff\xe0" + b"\x00" * 32
        res_jpg = client.post(
            "/api/v1/profile/photo",
            headers=headers,
            files={"file": ("avatar.jpg", jpg_bytes, "image/jpg")},
        )
        assert res_jpg.status_code == 200
        assert res_jpg.json()["profile_photo_url"] is not None

        # Explicit non-image content-type with valid bytes is still rejected.
        res_bad = client.post(
            "/api/v1/profile/photo",
            headers=headers,
            files={"file": ("avatar.png", png_bytes, "text/plain")},
        )
        assert res_bad.status_code == 400
    finally:
        client.app.dependency_overrides.pop(get_profile_service, None)


def test_supabase_storage_concurrent_uploads_thread_safe() -> None:
    from concurrent.futures import ThreadPoolExecutor

    from app.core.storage import SupabaseStorageService

    class _ThreadSafeBucket:
        def __init__(self) -> None:
            self.paths: list[str] = []

        def upload(self, *, path, file, file_options):
            self.paths.append(path)
            return path

    bucket = _ThreadSafeBucket()

    class _Root:
        def from_(self, _bucket):
            return bucket

    class _Client:
        storage = _Root()

    svc = SupabaseStorageService(
        supabase_url="https://example.supabase.co",
        secret_key="test-key",
        bucket="profile-photos",
        client=_Client(),  # type: ignore[arg-type]
    )

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(
            pool.map(
                lambda i: svc.upload_profile_photo(
                    object_path=f"u/{i}.png",
                    content=b"png",
                    content_type="image/png",
                ),
                range(12),
            )
        )

    assert len(results) == 12
    assert len(bucket.paths) == 12
