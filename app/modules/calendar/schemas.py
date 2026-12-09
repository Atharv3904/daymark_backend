from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.modules.task.schemas import TaskResponse

CalendarDayStatus = Literal[
    "completed",
    "partial",
    "pending",
    "missed",
    "no_scheduled_tasks",
]
CompletionSource = Literal["none", "automatic", "manual"]


class CalendarDaySummaryResponse(BaseModel):
    date: date
    status: CalendarDayStatus
    completion_percentage: int | None = None
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    overdue_tasks: int
    is_manually_completed: bool
    completion_source: CompletionSource
    is_current_day: bool


class CalendarMonthResponse(BaseModel):
    year: int
    month: int
    timezone: str
    current_local_date: date
    days: list[CalendarDaySummaryResponse]


class CalendarWeekResponse(BaseModel):
    week_start: date
    week_end: date
    timezone: str
    current_local_date: date
    days: list[CalendarDaySummaryResponse]


class CalendarSectionError(BaseModel):
    code: str
    message: str


class CalendarDayDetailResponse(BaseModel):
    summary: CalendarDaySummaryResponse | None = None
    timezone: str
    current_local_date: date
    tasks: list[TaskResponse] = Field(default_factory=list)
    manual_completion_at: datetime | None = None
    history_error: CalendarSectionError | None = None
    tasks_error: CalendarSectionError | None = None
