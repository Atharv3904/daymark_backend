from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    def __init__(
        self,
        *,
        status_code: int,
        error_code: str,
        message: str,
        details: object | None = None,
    ) -> None:
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
        self.details = details
        super().__init__(message)


class DuplicateEmailError(AppError):
    def __init__(
        self, message: str = "An account with this email already exists."
    ) -> None:
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            error_code="USER_ALREADY_EXISTS",
            message=message,
        )


class InvalidCredentialsError(AppError):
    def __init__(self, message: str = "Invalid email or password.") -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="INVALID_CREDENTIALS",
            message=message,
        )


class UnauthorizedError(AppError):
    def __init__(self, message: str = "Authentication required.") -> None:
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="UNAUTHORIZED",
            message=message,
        )


class InvalidResetTokenError(AppError):
    def __init__(
        self,
        message: str = "This reset link is invalid or has expired.",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="INVALID_RESET_TOKEN",
            message=message,
        )


class DatabaseUnavailableError(AppError):
    def __init__(self, message: str = "Service temporarily unavailable.") -> None:
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            error_code="DATABASE_UNAVAILABLE",
            message=message,
        )


class EmailDeliveryError(AppError):
    def __init__(
        self,
        message: str = "Unable to send email right now. Please try again later.",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            error_code="EMAIL_DELIVERY_FAILED",
            message=message,
        )


class ProfileNotFoundError(AppError):
    def __init__(self, message: str = "Profile not found.") -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="PROFILE_NOT_FOUND",
            message=message,
        )


class InvalidUploadError(AppError):
    def __init__(self, message: str = "Invalid image upload.") -> None:
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="INVALID_UPLOAD",
            message=message,
        )


class StorageUnavailableError(AppError):
    def __init__(
        self,
        message: str = "Profile photo storage is temporarily unavailable.",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            error_code="STORAGE_UNAVAILABLE",
            message=message,
        )


class TaskNotFoundError(AppError):
    def __init__(self, message: str = "Task not found.") -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="TASK_NOT_FOUND",
            message=message,
        )


class InvalidStatusTransitionError(AppError):
    def __init__(
        self,
        message: str = "Task status transition is not allowed.",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            error_code="INVALID_STATUS_TRANSITION",
            message=message,
        )


class TaskValidationError(AppError):
    def __init__(self, message: str = "Invalid task data.") -> None:
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            error_code="TASK_VALIDATION_ERROR",
            message=message,
        )


class CategoryNotFoundError(AppError):
    def __init__(self, message: str = "Category not found.") -> None:
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="CATEGORY_NOT_FOUND",
            message=message,
        )


class DuplicateCategoryError(AppError):
    def __init__(
        self,
        message: str = "A category with this name already exists.",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            error_code="DUPLICATE_CATEGORY",
            message=message,
        )


class BuiltInCategoryError(AppError):
    def __init__(
        self,
        message: str = "Built-in categories cannot be modified or deleted.",
    ) -> None:
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            error_code="BUILTIN_CATEGORY_IMMUTABLE",
            message=message,
        )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "message": exc.message,
                "error_code": exc.error_code,
                "details": exc.details,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        _: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        errors = exc.errors()
        first_msg = "Validation failed"
        if errors and isinstance(errors[0], dict):
            raw_msg = str(errors[0].get("msg", first_msg))
            first_msg = raw_msg.removeprefix("Value error, ")
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={
                "success": False,
                "message": first_msg,
                "error_code": "VALIDATION_ERROR",
                "details": [
                    {
                        "loc": list(err.get("loc", ())),
                        "msg": str(err.get("msg", "")).removeprefix("Value error, "),
                        "type": str(err.get("type", "")),
                    }
                    for err in errors
                ],
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_: Request, __: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "message": "An unexpected internal error occurred.",
                "error_code": "INTERNAL_SERVER_ERROR",
                "details": None,
            },
        )
