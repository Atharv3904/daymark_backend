from datetime import UTC, date, datetime, time
from typing import Any
from uuid import UUID, uuid4

from psycopg import Connection, OperationalError
from psycopg.errors import UniqueViolation
from psycopg_pool import PoolTimeout

from app.core.exceptions import (
    BuiltInCategoryError,
    CategoryNotFoundError,
    DatabaseUnavailableError,
    DuplicateCategoryError,
    InvalidStatusTransitionError,
    TaskNotFoundError,
    TaskValidationError,
)
from app.modules.task.repository import TaskRepository
from app.modules.task.schemas import (
    CategoryResponse,
    CreateCategoryRequest,
    CreateTaskRequest,
    TaskResponse,
    UpdateCategoryRequest,
    UpdateTaskRequest,
)

_ALLOWED_TRANSITIONS: dict[str, frozenset[str]] = {
    "pending": frozenset({"pending", "in_progress", "completed", "cancelled"}),
    "in_progress": frozenset(
        {"in_progress", "pending", "completed", "cancelled"}
    ),
    "completed": frozenset({"completed", "pending"}),
    "cancelled": frozenset({"cancelled"}),
}


class TaskService:
    def __init__(self, repository: TaskRepository | None = None) -> None:
        self._repository = repository or TaskRepository()

    def list_categories(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> list[CategoryResponse]:
        try:
            rows = self._repository.list_categories(connection, user_id=user_id)
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc
        return [self._to_category_response(row) for row in rows]

    def create_category(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        payload: CreateCategoryRequest,
    ) -> CategoryResponse:
        try:
            row = self._repository.create_category(
                connection,
                category_id=uuid4(),
                user_id=user_id,
                name=payload.name,
            )
        except UniqueViolation as exc:
            raise DuplicateCategoryError() from exc
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc
        return self._to_category_response(row)

    def update_category(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        category_id: UUID,
        payload: UpdateCategoryRequest,
    ) -> CategoryResponse:
        try:
            existing = self._repository.get_category_by_id(
                connection,
                category_id=category_id,
                user_id=user_id,
            )
            if existing is None:
                raise CategoryNotFoundError()
            if bool(existing[3]):
                raise BuiltInCategoryError()

            row = self._repository.update_category(
                connection,
                category_id=category_id,
                user_id=user_id,
                name=payload.name,
            )
        except UniqueViolation as exc:
            raise DuplicateCategoryError() from exc
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if row is None:
            raise CategoryNotFoundError()
        return self._to_category_response(row)

    def delete_category(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        category_id: UUID,
    ) -> None:
        try:
            existing = self._repository.get_category_by_id(
                connection,
                category_id=category_id,
                user_id=user_id,
            )
            if existing is None:
                raise CategoryNotFoundError()
            if bool(existing[3]):
                raise BuiltInCategoryError()

            deleted = self._repository.delete_category(
                connection,
                category_id=category_id,
                user_id=user_id,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if not deleted:
            raise CategoryNotFoundError()

    def list_tasks(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        status_filter: str | None = None,
        due_date_filter: date | None = None,
        category_id_filter: UUID | None = None,
    ) -> list[TaskResponse]:
        try:
            rows = self._repository.list_tasks(
                connection,
                user_id=user_id,
                status_filter=status_filter,
                due_date_filter=due_date_filter,
                category_id_filter=category_id_filter,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc
        return [self._to_task_response(row) for row in rows]

    def get_task(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        task_id: UUID,
    ) -> TaskResponse:
        try:
            row = self._repository.get_task_by_id(
                connection,
                task_id=task_id,
                user_id=user_id,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if row is None:
            raise TaskNotFoundError()
        return self._to_task_response(row)

    def create_task(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        payload: CreateTaskRequest,
    ) -> TaskResponse:
        try:
            if payload.category_id is not None:
                category = self._repository.get_category_by_id(
                    connection,
                    category_id=payload.category_id,
                    user_id=user_id,
                )
                if category is None:
                    raise CategoryNotFoundError()

            row = self._repository.create_task(
                connection,
                task_id=uuid4(),
                user_id=user_id,
                category_id=payload.category_id,
                title=payload.title,
                description=payload.description,
                start_date=payload.start_date,
                due_date=payload.due_date,
                start_time=payload.start_time,
                end_time=payload.end_time,
                priority=payload.priority,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc
        return self._to_task_response(row)

    def update_task(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        task_id: UUID,
        payload: UpdateTaskRequest,
    ) -> TaskResponse:
        fields = payload.model_dump(exclude_unset=True)
        try:
            existing = self._repository.get_task_by_id(
                connection,
                task_id=task_id,
                user_id=user_id,
            )
            if existing is None:
                raise TaskNotFoundError()

            if "category_id" in fields and fields["category_id"] is not None:
                category = self._repository.get_category_by_id(
                    connection,
                    category_id=fields["category_id"],
                    user_id=user_id,
                )
                if category is None:
                    raise CategoryNotFoundError()

            effective_start_date = (
                fields["start_date"]
                if "start_date" in fields
                else existing[6]
            )
            effective_due_date = (
                fields["due_date"] if "due_date" in fields else existing[7]
            )
            effective_start_time = (
                fields["start_time"]
                if "start_time" in fields
                else existing[8]
            )
            effective_end_time = (
                fields["end_time"] if "end_time" in fields else existing[9]
            )

            if (
                effective_start_date is not None
                and effective_due_date is not None
                and effective_due_date < effective_start_date
            ):
                raise TaskValidationError(
                    "due_date must be on or after start_date."
                )
            if (
                effective_start_time is not None
                and effective_end_time is not None
                and effective_start_date == effective_due_date
                and effective_end_time <= effective_start_time
            ):
                raise TaskValidationError(
                    "end_time must be after start_time."
                )

            current_status = str(existing[11])
            if "status" in fields:
                new_status = fields["status"]
                if new_status is None:
                    raise TaskValidationError("status cannot be null.")
                allowed = _ALLOWED_TRANSITIONS.get(current_status, frozenset())
                if new_status not in allowed:
                    raise InvalidStatusTransitionError(
                        f"Cannot transition task from '{current_status}' to '{new_status}'."
                    )
                if new_status == "completed" and current_status != "completed":
                    fields["completed_at"] = datetime.now(UTC)
                elif (
                    current_status == "completed" and new_status != "completed"
                ):
                    fields["completed_at"] = None

            updated = self._repository.update_task(
                connection,
                task_id=task_id,
                user_id=user_id,
                fields=fields,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if updated is None:
            raise TaskNotFoundError()
        return self._to_task_response(updated)

    def delete_task(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        task_id: UUID,
    ) -> None:
        try:
            deleted = self._repository.soft_delete_task(
                connection,
                task_id=task_id,
                user_id=user_id,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        if not deleted:
            raise TaskNotFoundError()

    def get_daily_task_counts(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        selected_date: date,
        current_local_date: date,
        current_local_time: time,
    ) -> tuple[int, int, int, int]:
        try:
            return self._repository.get_daily_task_counts(
                connection,
                user_id=user_id,
                selected_date=selected_date,
                current_local_date=current_local_date,
                current_local_time=current_local_time,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

    def get_upcoming_tasks(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        selected_date: date,
        current_local_date: date,
        current_local_time: time,
        limit: int = 5,
    ) -> list[TaskResponse]:
        try:
            rows = self._repository.get_upcoming_tasks(
                connection,
                user_id=user_id,
                selected_date=selected_date,
                current_local_date=current_local_date,
                current_local_time=current_local_time,
                limit=limit,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc
        return [self._to_task_response(row) for row in rows]

    @staticmethod
    def _to_category_response(row: tuple[Any, ...]) -> CategoryResponse:
        return CategoryResponse(
            id=row[0],
            name=row[1],
            is_built_in=bool(row[2]),
            created_at=row[3],
            updated_at=row[4],
        )

    @staticmethod
    def _to_task_response(row: tuple[Any, ...]) -> TaskResponse:
        return TaskResponse(
            id=row[0],
            user_id=row[1],
            category_id=row[2],
            category_name=row[3],
            title=row[4],
            description=row[5],
            start_date=row[6],
            due_date=row[7],
            start_time=row[8],
            end_time=row[9],
            priority=row[10],
            status=row[11],
            completed_at=row[12],
            created_at=row[13],
            updated_at=row[14],
        )
