from fastapi.testclient import TestClient

from app.core.exceptions import StorageUnavailableError
from app.modules.profile.router import get_profile_service
from app.modules.profile.service import ProfileService


class _FakeStorageService:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.deleted_paths: list[str] = []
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
        return f"https://storage.example.test/{object_path}"

    def delete_profile_photo(self, *, object_path: str) -> None:
        self.deleted_paths.append(object_path)
        self.files.pop(object_path, None)

    def get_public_url(self, *, object_path: str) -> str | None:
        if object_path in self.files:
            return f"https://storage.example.test/{object_path}"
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
        assert url1 and url1.startswith("https://storage.example.test/")
        assert len(fake_storage.files) == 1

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
