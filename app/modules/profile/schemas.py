from datetime import datetime, time
from typing import Literal
from uuid import UUID
from zoneinfo import available_timezones

from pydantic import BaseModel, field_validator

_VALID_TIMEZONES = available_timezones()
ThemePreference = Literal["system", "light", "dark"]


def _validate_iana_timezone(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned or cleaned not in _VALID_TIMEZONES:
        raise ValueError("Invalid IANA timezone identifier")
    return cleaned


class UpdateProfileRequest(BaseModel):
    full_name: str | None = None
    timezone: str | None = None

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) > 120:
            raise ValueError("Full name must be at most 120 characters")
        return cleaned or None

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str | None) -> str | None:
        return _validate_iana_timezone(value)


class ProfileResponse(BaseModel):
    user_id: UUID
    email: str
    full_name: str | None = None
    profile_photo_url: str | None = None
    timezone: str
    theme_preference: ThemePreference
    created_at: datetime
    updated_at: datetime


class UpdateProfileSettingsRequest(BaseModel):
    timezone: str | None = None
    theme_preference: ThemePreference | None = None
    global_notifications_enabled: bool | None = None
    daily_reminder_enabled: bool | None = None
    daily_reminder_time: time | None = None

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str | None) -> str | None:
        return _validate_iana_timezone(value)


class ProfileSettingsResponse(BaseModel):
    timezone: str
    theme_preference: ThemePreference
    global_notifications_enabled: bool
    daily_reminder_enabled: bool
    daily_reminder_time: str | None = None
    updated_at: datetime
