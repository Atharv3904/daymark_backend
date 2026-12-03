from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from psycopg import Connection

from app.core.database import get_db_connection
from app.core.security import get_current_user_id
from app.modules.task.schemas import (
    CategoryResponse,
    CreateCategoryRequest,
    CreateTaskRequest,
    TaskResponse,
    TaskStatus,
    UpdateCategoryRequest,
    UpdateTaskRequest,
)
from app.modules.task.service import TaskService

router = APIRouter(prefix="/api/v1", tags=["tasks"])


def get_task_service() -> TaskService:
    return TaskService()


@router.get(
    "/categories",
    response_model=list[CategoryResponse],
    status_code=status.HTTP_200_OK,
)
def list_categories(
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: TaskService = Depends(get_task_service),
) -> list[CategoryResponse]:
    return service.list_categories(connection, user_id=user_id)


@router.post(
    "/categories",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_category(
    payload: CreateCategoryRequest,
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: TaskService = Depends(get_task_service),
) -> CategoryResponse:
    return service.create_category(connection, user_id=user_id, payload=payload)


@router.patch(
    "/categories/{category_id}",
    response_model=CategoryResponse,
    status_code=status.HTTP_200_OK,
)
def update_category(
    category_id: UUID,
    payload: UpdateCategoryRequest,
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: TaskService = Depends(get_task_service),
) -> CategoryResponse:
    return service.update_category(
        connection,
        user_id=user_id,
        category_id=category_id,
        payload=payload,
    )


@router.delete(
    "/categories/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_category(
    category_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: TaskService = Depends(get_task_service),
) -> None:
    service.delete_category(
        connection,
        user_id=user_id,
        category_id=category_id,
    )


@router.get(
    "/tasks",
    response_model=list[TaskResponse],
    status_code=status.HTTP_200_OK,
)
def list_tasks(
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    due_date: date | None = Query(default=None),
    category_id: UUID | None = Query(default=None),
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: TaskService = Depends(get_task_service),
) -> list[TaskResponse]:
    return service.list_tasks(
        connection,
        user_id=user_id,
        status_filter=status_filter,
        due_date_filter=due_date,
        category_id_filter=category_id,
    )


@router.post(
    "/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    payload: CreateTaskRequest,
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: TaskService = Depends(get_task_service),
) -> TaskResponse:
    return service.create_task(connection, user_id=user_id, payload=payload)


@router.get(
    "/tasks/{task_id}",
    response_model=TaskResponse,
    status_code=status.HTTP_200_OK,
)
def get_task(
    task_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: TaskService = Depends(get_task_service),
) -> TaskResponse:
    return service.get_task(connection, user_id=user_id, task_id=task_id)


@router.patch(
    "/tasks/{task_id}",
    response_model=TaskResponse,
    status_code=status.HTTP_200_OK,
)
def update_task(
    task_id: UUID,
    payload: UpdateTaskRequest,
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: TaskService = Depends(get_task_service),
) -> TaskResponse:
    return service.update_task(
        connection,
        user_id=user_id,
        task_id=task_id,
        payload=payload,
    )


@router.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_task(
    task_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: TaskService = Depends(get_task_service),
) -> None:
    service.delete_task(connection, user_id=user_id, task_id=task_id)
