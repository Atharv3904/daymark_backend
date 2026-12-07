from datetime import date

from pydantic import BaseModel


class DailyProductivityPoint(BaseModel):
    date: date
    day_label: str
    eligible_tasks: int
    completed_tasks: int
    completion_percentage: int | None = None
    is_productive: bool


class WeeklyProductivityResponse(BaseModel):
    week_start: date
    week_end: date
    eligible_tasks: int
    completed_tasks: int
    completion_percentage: int
    previous_week_percentage: int | None = None
    delta_percentage: int | None = None
    days: list[DailyProductivityPoint]


class StreakSummaryResponse(BaseModel):
    current_streak: int
    longest_streak: int
    total_productive_days: int


class ProductivityOverviewResponse(BaseModel):
    date: date
    timezone: str
    daily_eligible_tasks: int
    daily_completed_tasks: int
    daily_completion_percentage: int
    weekly_score: int
    monthly_score: int
    streaks: StreakSummaryResponse


class HeatmapDayResponse(BaseModel):
    date: date
    eligible_tasks: int
    completed_tasks: int
    completion_percentage: int | None = None
    is_productive: bool
