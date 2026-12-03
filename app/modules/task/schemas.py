from datetime import date, datetime, time
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, field_validator, model_validator

TaskPriority = Literal["low", "medium", "high", "urgent"]
TaskStatus = Literal["pending", "in_progress", "completed", "cancelled"]


class CreateCategoryRequest(BaseModel):
    name: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Category name cannot be empty")
        if len(cleaned) > 60:
            raise ValueError("Category name must be at most 60 characters")
        return cleaned


class UpdateCategoryRequest(BaseModel):
    name: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Category name cannot be empty")
        if len(cleaned) > 60:
            raise ValueError("Category name must be at most 60 characters")
        return cleaned


class CategoryResponse(BaseModel):
    id: UUID
    name: str
    is_built_in: bool
    created_at: datetime
    updated_at: datetime


class CreateTaskRequest(BaseModel):
    title: str
    description: str | None = None
    category_id: UUID | None = None
    start_date: date | None = None
    due_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    priority: TaskPriority = "medium"

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Task title cannot be empty")
        if len(cleaned) > 200:
            raise ValueError("Task title must be at most 200 characters")
        return cleaned

    @model_validator(mode="after")
    def validate_schedule(self) -> "CreateTaskRequest":
        if (
            self.start_date is not None
            and self.due_date is not None
            and self.due_date < self.start_date
        ):
            raise ValueError("due_date must be on or after start_date")
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.start_date == self.due_date
            and self.end_time <= self.start_time
        ):
            raise ValueError("end_time must be after start_time")
        return self


class UpdateTaskRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    category_id: UUID | None = None
    start_date: date | None = None
    due_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    priority: TaskPriority | None = None
    status: TaskStatus | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Task title cannot be empty")
        if len(cleaned) > 200:
            raise ValueError("Task title must be at most 200 characters")
        return cleaned


class TaskResponse(BaseModel):
    id: UUID
    user_id: UUID
    category_id: UUID | None = None
    category_name: str | None = None
    title: str
    description: str | None = None
    start_date: date | None = None
    due_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    priority: TaskPriority
    status: TaskStatus
    completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
