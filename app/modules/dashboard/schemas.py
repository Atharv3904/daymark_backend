from datetime import date, time
from uuid import UUID

from pydantic import BaseModel

from app.modules.productivity.schemas import (
    StreakSummaryResponse,
    WeeklyProductivityResponse,
)
from app.modules.task.schemas import TaskPriority, TaskStatus


class DashboardUserSummary(BaseModel):
    full_name: str | None = None
    profile_photo_url: str | None = None
    timezone: str


class DashboardDailySummary(BaseModel):
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    overdue_tasks: int
    completion_percentage: int


class DashboardUpcomingTask(BaseModel):
    id: UUID
    title: str
    due_date: date
    start_time: time | None = None
    end_time: time | None = None
    priority: TaskPriority
    status: TaskStatus
    category_name: str | None = None


class DashboardResponse(BaseModel):
    selected_date: date
    current_local_date: date
    timezone: str
    user: DashboardUserSummary
    daily_summary: DashboardDailySummary
    weekly_summary: WeeklyProductivityResponse
    streaks: StreakSummaryResponse
    upcoming_tasks: list[DashboardUpcomingTask]
