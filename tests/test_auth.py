from datetime import UTC, datetime, timedelta
import json
import logging
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import httpx
import jwt
from fastapi.testclient import TestClient
from psycopg import Connection
from psycopg_pool import PoolTimeout

from app.core.config import settings
from app.core.email import ResendEmailService, build_password_reset_url
from app.core.exceptions import EmailDeliveryError
from app.core.security import generate_opaque_token, hash_token, verify_password
from app.modules.authentication.repository import AuthRepository
from app.modules.authentication.router import get_auth_service
from app.modules.authentication.service import AuthService


def test_health_endpoints_preserved(client: TestClient) -> None:
    res = client.get("/hii")
    assert res.status_code == 200
    assert res.json() == {"message": "Welcome to DayMark Backend"}


def test_register_issues_tokens_and_creates_user_and_profile(
    client: TestClient,
    db_connection: Connection,
) -> None:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": "  User@Example.COM ", "password": "Password123"},
    )
    assert res.status_code == 201
    body = res.json()
    assert body["email"] == "user@example.com"
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]
    assert "password" not in body
    assert "password_hash" not in body

    with db_connection.cursor() as cur:
        cur.execute(
            "SELECT email, password_hash, created_by, updated_by FROM users WHERE id = %s",
            (body["user_id"],),
        )
        row = cur.fetchone()
        assert row is not None
        assert row[0] == "user@example.com"
        assert row[1].startswith("$argon2id$")
        assert verify_password("Password123", row[1]) is True
        assert str(row[2]) == body["user_id"]
        assert str(row[3]) == body["user_id"]

        cur.execute(
            "SELECT user_id FROM profiles WHERE user_id = %s",
            (body["user_id"],),
        )
        assert cur.fetchone() is not None


def test_register_duplicate_email_and_short_password(client: TestClient) -> None:
    short_pw = client.post(
        "/api/v1/auth/register",
        json={"email": "a@b.com", "password": "1234567"},
    )
    assert short_pw.status_code == 422
    assert short_pw.json()["error_code"] == "VALIDATION_ERROR"

    first = client.post(
        "/api/v1/auth/register",
        json={"email": "dup@example.com", "password": "        "},
    )
    assert first.status_code == 201

    second = client.post(
        "/api/v1/auth/register",
        json={"email": " DUP@example.com ", "password": "Password123"},
    )
    assert second.status_code == 409
    assert second.json()["error_code"] == "USER_ALREADY_EXISTS"


def test_login_and_me_endpoint_and_jwt_validation(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"email": "login@example.com", "password": "Password123"},
    )

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "WrongPassword123"},
    )
    assert bad.status_code == 401
    assert bad.json()["error_code"] == "INVALID_CREDENTIALS"

    good = client.post(
        "/api/v1/auth/login",
        json={"email": "LOGIN@example.com", "password": "Password123"},
    )
    assert good.status_code == 200
    access = good.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access}"})
    assert me.status_code == 200
    assert me.json()["email"] == "login@example.com"

    no_auth = client.get("/api/v1/auth/me")
    assert no_auth.status_code == 401

    expired = jwt.encode(
        {
            "sub": str(uuid4()),
            "type": "access",
            "iat": int((datetime.now(UTC) - timedelta(minutes=30)).timestamp()),
            "exp": int((datetime.now(UTC) - timedelta(minutes=1)).timestamp()),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    exp_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired}"},
    )
    assert exp_res.status_code == 401


def test_refresh_rotation_and_reuse_detection(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "rot@example.com", "password": "Password123"},
    )
    r1 = reg.json()["refresh_token"]

    ref1 = client.post("/api/v1/auth/refresh", json={"refresh_token": r1})
    assert ref1.status_code == 200
    r2 = ref1.json()["refresh_token"]
    assert r2 != r1

    # Reusing r1 must fail AND revoke the entire family (including r2).
    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": r1})
    assert reuse.status_code == 401

    after_reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": r2})
    assert after_reuse.status_code == 401


def test_logout_single_session_and_global(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "out@example.com", "password": "Password123"},
    )
    r1 = reg.json()["refresh_token"]

    login2 = client.post(
        "/api/v1/auth/login",
        json={"email": "out@example.com", "password": "Password123"},
    )
    a2 = login2.json()["access_token"]
    r2 = login2.json()["refresh_token"]

    # Logout session 1 only.
    out1 = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {a2}"},
        json={"global": False, "refresh_token": r1},
    )
    assert out1.status_code == 200
    assert (
        client.post("/api/v1/auth/refresh", json={"refresh_token": r1}).status_code
        == 401
    )
    # Session 2 still valid until global logout.
    ref2 = client.post("/api/v1/auth/refresh", json={"refresh_token": r2})
    assert ref2.status_code == 200
    r2_new = ref2.json()["refresh_token"]

    out_global = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {a2}"},
        json={"global": True},
    )
    assert out_global.status_code == 200
    assert (
        client.post("/api/v1/auth/refresh", json={"refresh_token": r2_new}).status_code
        == 401
    )


def test_forgot_and_reset_password_revokes_sessions(
    client: TestClient,
    caplog,
) -> None:
    sent_emails: list[dict[str, object]] = []

    class _FakeEmailService:
        def send_password_reset_email(
            self,
            *,
            to_email: str,
            reset_url: str,
            expires_in_minutes: int,
        ) -> None:
            sent_emails.append(
                {
                    "to_email": to_email,
                    "reset_url": reset_url,
                    "expires_in_minutes": expires_in_minutes,
                }
            )

    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "reset@example.com", "password": "OldPassword1"},
    )
    refresh_tok = reg.json()["refresh_token"]

    client.app.dependency_overrides[get_auth_service] = lambda: AuthService(
        email_service=_FakeEmailService()
    )
    try:
        with caplog.at_level(logging.INFO):
            # Neutral response for unknown email (no email sent).
            unknown = client.post(
                "/api/v1/auth/forgot-password",
                json={"email": "nobody@example.com"},
            )
            assert unknown.status_code == 200
            assert len(sent_emails) == 0

            known = client.post(
                "/api/v1/auth/forgot-password",
                json={"email": "reset@example.com"},
            )
            assert known.status_code == 200
            assert known.json() == unknown.json()
            assert len(sent_emails) == 1

        reset_url = str(sent_emails[0]["reset_url"])
        assert reset_url.startswith("daymark://app/reset-password?token=")
        raw_reset = parse_qs(urlparse(reset_url).query)["token"][0]
        assert raw_reset not in caplog.text

        short_reset = client.post(
            "/api/v1/auth/reset-password",
            json={"token": raw_reset, "new_password": "123"},
        )
        assert short_reset.status_code == 422

        ok_reset = client.post(
            "/api/v1/auth/reset-password",
            json={"token": raw_reset, "new_password": "NewPassword2"},
        )
        assert ok_reset.status_code == 200

        # Token is single-use.
        reuse_reset = client.post(
            "/api/v1/auth/reset-password",
            json={"token": raw_reset, "new_password": "AnotherPass3"},
        )
        assert reuse_reset.status_code == 400

        # Prior refresh token was revoked on password reset.
        assert (
            client.post(
                "/api/v1/auth/refresh", json={"refresh_token": refresh_tok}
            ).status_code
            == 401
        )

        # New password works for login.
        new_login = client.post(
            "/api/v1/auth/login",
            json={"email": "reset@example.com", "password": "NewPassword2"},
        )
        assert new_login.status_code == 200
    finally:
        client.app.dependency_overrides.pop(get_auth_service, None)


def test_expired_reset_token_rejected(
    client: TestClient,
    db_connection: Connection,
) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "expired@example.com", "password": "OldPassword1"},
    )
    user_id = reg.json()["user_id"]
    raw_reset = generate_opaque_token()
    AuthRepository().create_password_reset_token(
        db_connection,
        user_id=user_id,
        token_hash=hash_token(raw_reset),
        expires_at=datetime.now(UTC) - timedelta(minutes=1),
    )

    res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_reset, "new_password": "NewPassword2"},
    )
    assert res.status_code == 400
    assert res.json()["error_code"] == "INVALID_RESET_TOKEN"


def test_resend_email_service_sends_html_and_text_and_handles_errors() -> None:
    captured: list[dict[str, object]] = []

    def _ok_handler(request: httpx.Request) -> httpx.Response:
        captured.append(json.loads(request.content.decode("utf-8")))
        assert request.headers["Authorization"] == "Bearer re_test_key"
        return httpx.Response(200, json={"id": "email_123"})

    ok_client = httpx.Client(transport=httpx.MockTransport(_ok_handler))
    service = ResendEmailService(
        api_key="re_test_key",
        from_email="DayMark <no-reply@daymark.app>",
        client=ok_client,
    )
    reset_url = build_password_reset_url("daymark://app/reset-password", "tok_123")
    service.send_password_reset_email(
        to_email="user@example.com",
        reset_url=reset_url,
        expires_in_minutes=30,
    )
    assert len(captured) == 1
    assert captured[0]["to"] == ["user@example.com"]
    assert reset_url in str(captured[0]["html"])
    assert reset_url in str(captured[0]["text"])

    def _fail_handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(422, json={"message": "invalid domain"})

    fail_client = httpx.Client(transport=httpx.MockTransport(_fail_handler))
    failing_service = ResendEmailService(
        api_key="re_test_key",
        from_email="DayMark <no-reply@daymark.app>",
        client=fail_client,
    )
    try:
        failing_service.send_password_reset_email(
            to_email="user@example.com",
            reset_url=reset_url,
            expires_in_minutes=30,
        )
        raise AssertionError("Expected EmailDeliveryError")
    except EmailDeliveryError:
        pass

    missing_key_service = ResendEmailService(api_key="", from_email="a@b.com")
    try:
        missing_key_service.send_password_reset_email(
            to_email="user@example.com",
            reset_url=reset_url,
            expires_in_minutes=30,
        )
        raise AssertionError("Expected EmailDeliveryError")
    except EmailDeliveryError:
        pass


def test_db_unavailable_returns_safe_503(client: TestClient) -> None:
    class _DownRepo(AuthRepository):
        def get_user_by_email(self, connection, *, email):
            raise PoolTimeout("pool exhausted")

    client.app.dependency_overrides[get_auth_service] = lambda: AuthService(
        _DownRepo()
    )
    try:
        res = client.post(
            "/api/v1/auth/login",
            json={"email": "a@b.com", "password": "Password123"},
        )
        assert res.status_code == 503
        assert res.json()["error_code"] == "DATABASE_UNAVAILABLE"
    finally:
        client.app.dependency_overrides.pop(get_auth_service, None)


def test_change_password_success_validation_and_revokes_refresh_tokens(
    client: TestClient,
) -> None:
    # Unauthenticated rejected.
    unauth = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "Password123", "new_password": "NewPassword456"},
    )
    assert unauth.status_code == 401

    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "changepw@example.com", "password": "Password123"},
    )
    access_token = reg.json()["access_token"]
    refresh_token = reg.json()["refresh_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    # Weak new password -> 422.
    weak = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "Password123", "new_password": "short"},
    )
    assert weak.status_code == 422

    # Identical new_password == current_password -> 422.
    same = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "Password123", "new_password": "Password123"},
    )
    assert same.status_code == 422

    # Wrong current password -> 401.
    wrong = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "WrongPassword", "new_password": "NewPassword456"},
    )
    assert wrong.status_code == 401

    # Success -> 200 and revokes refresh tokens.
    ok = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "Password123", "new_password": "NewPassword456"},
    )
    assert ok.status_code == 200

    assert (
        client.post(
            "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
        ).status_code
        == 401
    )

    # Old password fails login; new password succeeds.
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "changepw@example.com", "password": "Password123"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "changepw@example.com", "password": "NewPassword456"},
        ).status_code
        == 200
    )


def test_delete_account_cascades_cleans_photo_and_rejects_old_jwt(
    client: TestClient,
    db_connection: Connection,
) -> None:
    deleted_photos: list[str] = []

    class _FakeStorage:
        def upload_profile_photo(self, *, object_path, content, content_type):
            return object_path

        def delete_profile_photo(self, *, object_path):
            deleted_photos.append(object_path)

        def create_signed_url(self, *, object_path, expires_in=3600):
            return f"https://storage.example.test/sign/{object_path}"

    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "delete@example.com", "password": "Password123"},
    )
    user_id = reg.json()["user_id"]
    access_token = reg.json()["access_token"]
    refresh_token = reg.json()["refresh_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    # Create a task and set a profile_photo_path to verify cascade + storage cleanup.
    task_res = client.post(
        "/api/v1/tasks",
        headers=headers,
        json={"title": "Task to cascade", "due_date": "2026-12-10"},
    )
    assert task_res.status_code == 201

    with db_connection.cursor() as cur:
        cur.execute(
            "UPDATE profiles SET profile_photo_path = %s WHERE user_id = %s",
            (f"{user_id}/avatar_test.png", user_id),
        )
    db_connection.commit()

    client.app.dependency_overrides[get_auth_service] = lambda: AuthService(
        storage_service=_FakeStorage()
    )
    try:
        # Wrong password -> 401.
        wrong = client.post(
            "/api/v1/auth/delete-account",
            headers=headers,
            json={"password": "WrongPassword"},
        )
        assert wrong.status_code == 401

        # Correct password -> 200, cascades DB, deletes photo.
        ok = client.post(
            "/api/v1/auth/delete-account",
            headers=headers,
            json={"password": "Password123"},
        )
        assert ok.status_code == 200
        assert deleted_photos == [f"{user_id}/avatar_test.png"]
    finally:
        client.app.dependency_overrides.pop(get_auth_service, None)

    # DB rows cascaded.
    with db_connection.cursor() as cur:
        cur.execute("SELECT 1 FROM users WHERE id = %s", (user_id,))
        assert cur.fetchone() is None
        cur.execute("SELECT 1 FROM profiles WHERE user_id = %s", (user_id,))
        assert cur.fetchone() is None
        cur.execute("SELECT 1 FROM tasks WHERE user_id = %s", (user_id,))
        assert cur.fetchone() is None
        cur.execute("SELECT 1 FROM refresh_tokens WHERE user_id = %s", (user_id,))
        assert cur.fetchone() is None

    # Previously issued JWT is rejected on protected endpoints.
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert client.get("/api/v1/profile", headers=headers).status_code == 401
    assert client.get("/api/v1/tasks", headers=headers).status_code == 401
    assert (
        client.post(
            "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
        ).status_code
        == 401
    )
