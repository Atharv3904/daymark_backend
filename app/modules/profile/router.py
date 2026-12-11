from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile, status
from psycopg import Connection

from app.core.config import settings
from app.core.database import get_db_connection
from app.core.exceptions import InvalidUploadError
from app.core.security import get_current_user_id
from app.core.storage import get_shared_storage_service
from app.modules.profile.schemas import (
    ProfileResponse,
    ProfileSettingsResponse,
    UpdateProfileRequest,
    UpdateProfileSettingsRequest,
)
from app.modules.profile.service import ProfileService

router = APIRouter(prefix="/api/v1/profile", tags=["profile"])


def get_profile_service() -> ProfileService:
    return ProfileService(storage_service=get_shared_storage_service())


@router.get(
    "",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
)
def get_profile(
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: ProfileService = Depends(get_profile_service),
) -> ProfileResponse:
    return service.get_profile(connection, user_id=user_id)


@router.patch(
    "",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
)
def update_profile(
    payload: UpdateProfileRequest,
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: ProfileService = Depends(get_profile_service),
) -> ProfileResponse:
    return service.update_profile(connection, user_id=user_id, payload=payload)


@router.post(
    "/photo",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
)
def upload_profile_photo(
    file: UploadFile = File(...),
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: ProfileService = Depends(get_profile_service),
) -> ProfileResponse:
    content = file.file.read(settings.profile_photo_max_bytes + 1)
    if len(content) > settings.profile_photo_max_bytes:
        raise InvalidUploadError("Profile photo must be 5 MB or smaller.")
    return service.upload_photo(
        connection,
        user_id=user_id,
        content=content,
        content_type=file.content_type,
    )


@router.delete(
    "/photo",
    response_model=ProfileResponse,
    status_code=status.HTTP_200_OK,
)
def delete_profile_photo(
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: ProfileService = Depends(get_profile_service),
) -> ProfileResponse:
    return service.delete_photo(connection, user_id=user_id)


@router.get(
    "/settings",
    response_model=ProfileSettingsResponse,
    status_code=status.HTTP_200_OK,
)
def get_profile_settings(
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: ProfileService = Depends(get_profile_service),
) -> ProfileSettingsResponse:
    return service.get_settings(connection, user_id=user_id)


@router.patch(
    "/settings",
    response_model=ProfileSettingsResponse,
    status_code=status.HTTP_200_OK,
)
def update_profile_settings(
    payload: UpdateProfileSettingsRequest,
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: ProfileService = Depends(get_profile_service),
) -> ProfileSettingsResponse:
    return service.update_settings(connection, user_id=user_id, payload=payload)
