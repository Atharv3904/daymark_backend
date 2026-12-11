from uuid import UUID

from fastapi import APIRouter, Body, Depends, status
from psycopg import Connection

from app.core.database import get_db_connection
from app.core.security import get_current_user_id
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
from app.modules.authentication.service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])


def get_auth_service() -> AuthService:
    return AuthService()


@router.post(
    "/register",
    response_model=AuthSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    payload: RegisterRequest,
    connection: Connection = Depends(get_db_connection),
    service: AuthService = Depends(get_auth_service),
) -> AuthSessionResponse:
    return service.register(connection, payload)


@router.post(
    "/login",
    response_model=AuthSessionResponse,
    status_code=status.HTTP_200_OK,
)
def login_user(
    payload: LoginRequest,
    connection: Connection = Depends(get_db_connection),
    service: AuthService = Depends(get_auth_service),
) -> AuthSessionResponse:
    return service.login(connection, payload)


@router.post(
    "/refresh",
    response_model=AuthSessionResponse,
    status_code=status.HTTP_200_OK,
)
def refresh_tokens(
    payload: RefreshRequest,
    connection: Connection = Depends(get_db_connection),
    service: AuthService = Depends(get_auth_service),
) -> AuthSessionResponse:
    return service.refresh(connection, payload)


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def logout_user(
    payload: LogoutRequest = Body(default_factory=LogoutRequest),
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    return service.logout(connection, user_id=user_id, payload=payload)


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
)
def get_current_user(
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    return service.get_me(connection, user_id=user_id)


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def forgot_password(
    payload: ForgotPasswordRequest,
    connection: Connection = Depends(get_db_connection),
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    return service.forgot_password(connection, payload)


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def reset_password(
    payload: ResetPasswordRequest,
    connection: Connection = Depends(get_db_connection),
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    return service.reset_password(connection, payload)


@router.post(
    "/change-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def change_password(
    payload: ChangePasswordRequest,
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    return service.change_password(connection, user_id=user_id, payload=payload)


@router.post(
    "/delete-account",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def delete_account(
    payload: DeleteAccountRequest,
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    return service.delete_account(connection, user_id=user_id, payload=payload)
