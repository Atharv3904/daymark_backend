import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    database_url: str
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 30
    password_reset_token_expire_minutes: int = 30
    resend_api_key: str = ""
    email_from: str = "DayMark <onboarding@resend.dev>"
    password_reset_url_base: str = "daymark://app/reset-password"
    supabase_url: str = ""
    supabase_secret_key: str = ""
    supabase_storage_bucket: str = "profile-photos"
    profile_photo_max_bytes: int = 5 * 1024 * 1024
    app_name: str = "DayMark Backend"


def load_settings() -> Settings:
    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise RuntimeError("DATABASE_URL is not configured")

    jwt_secret = os.getenv("JWT_SECRET", "").strip()
    if not jwt_secret:
        raise RuntimeError("JWT_SECRET is not configured")

    return Settings(
        database_url=database_url,
        jwt_secret=jwt_secret,
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256").strip() or "HS256",
        access_token_expire_minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15")),
        refresh_token_expire_days=int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "30")),
        password_reset_token_expire_minutes=int(
            os.getenv("PASSWORD_RESET_TOKEN_EXPIRE_MINUTES", "30")
        ),
        resend_api_key=os.getenv("RESEND_API_KEY", "").strip(),
        email_from=(
            os.getenv("EMAIL_FROM", "DayMark <onboarding@resend.dev>").strip()
            or "DayMark <onboarding@resend.dev>"
        ),
        password_reset_url_base=(
            os.getenv(
                "PASSWORD_RESET_URL_BASE",
                "daymark://app/reset-password",
            ).strip()
            or "daymark://app/reset-password"
        ),
        supabase_url=os.getenv("SUPABASE_URL", "").strip(),
        supabase_secret_key=os.getenv("SUPABASE_SECRET_KEY", "").strip(),
        supabase_storage_bucket=(
            os.getenv("SUPABASE_STORAGE_BUCKET", "profile-photos").strip()
            or "profile-photos"
        ),
        profile_photo_max_bytes=int(
            os.getenv("PROFILE_PHOTO_MAX_BYTES", str(5 * 1024 * 1024))
        ),
    )


settings = load_settings()
