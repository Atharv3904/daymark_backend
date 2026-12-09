from calendar import monthrange
from datetime import date, timedelta
from uuid import UUID, uuid4

from fastapi import status
from psycopg import Connection, OperationalError
from psycopg_pool import PoolTimeout

from app.core.exceptions import AppError, DatabaseUnavailableError
from app.modules.calendar.repository import CalendarRepository
from app.modules.calendar.schemas import (
    CalendarDayDetailResponse,
    CalendarDayStatus,
    CalendarDaySummaryResponse,
    CalendarMonthResponse,
    CalendarSectionError,
    CalendarWeekResponse,
    CompletionSource,
)
from app.modules.insights.repository import ProductivityRepository
from app.modules.insights.service import ProductivityService
from app.modules.task.service import TaskService


class CalendarService:
    def __init__(
        self,
        repository: CalendarRepository | None = None,
        productivity_repository: ProductivityRepository | None = None,
        productivity_service: ProductivityService | None = None,
        task_service: TaskService | None = None,
    ) -> None:
        self._repository = repository or CalendarRepository()
        self._productivity_repository = (
            productivity_repository or ProductivityRepository()
        )
        self._productivity_service = (
            productivity_service or ProductivityService(self._productivity_repository)
        )
        self._task_service = task_service or TaskService()

    def get_month(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        year: int,
        month: int,
    ) -> CalendarMonthResponse:
        if year < 1970 or year > 2100:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                error_code="CALENDAR_INVALID_YEAR",
                message="Year must be between 1970 and 2100.",
            )
        if month < 1 or month > 12:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                error_code="CALENDAR_INVALID_MONTH",
                message="Month must be between 1 and 12.",
            )

        tz_name, _, now_local = (
            self._productivity_service.resolve_timezone_and_today(
                connection,
                user_id=user_id,
            )
        )
        current_local_date = now_local.date()
        current_local_time = now_local.time()

        _, days_in_month = monthrange(year, month)
        start_date = date(year, month, 1)
        end_date = date(year, month, days_in_month)

        days = self._build_day_summaries(
            connection,
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            current_local_date=current_local_date,
            current_local_time=current_local_time,
        )

        return CalendarMonthResponse(
            year=year,
            month=month,
            timezone=tz_name,
            current_local_date=current_local_date,
            days=days,
        )

    def get_week(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        target_date: date | None = None,
    ) -> CalendarWeekResponse:
        tz_name, _, now_local = (
            self._productivity_service.resolve_timezone_and_today(
                connection,
                user_id=user_id,
            )
        )
        current_local_date = now_local.date()
        current_local_time = now_local.time()

        anchor = target_date or current_local_date
        week_start = anchor - timedelta(days=anchor.weekday())
        week_end = week_start + timedelta(days=6)

        days = self._build_day_summaries(
            connection,
            user_id=user_id,
            start_date=week_start,
            end_date=week_end,
            current_local_date=current_local_date,
            current_local_time=current_local_time,
        )

        return CalendarWeekResponse(
            week_start=week_start,
            week_end=week_end,
            timezone=tz_name,
            current_local_date=current_local_date,
            days=days,
        )

    def get_day(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        target_date: date | None = None,
    ) -> CalendarDayDetailResponse:
        tz_name, _, now_local = (
            self._productivity_service.resolve_timezone_and_today(
                connection,
                user_id=user_id,
            )
        )
        current_local_date = now_local.date()
        current_local_time = now_local.time()
        resolved_date = target_date or current_local_date

        summary: CalendarDaySummaryResponse | None = None
        manual_completion_at = None
        history_error: CalendarSectionError | None = None
        tasks_error: CalendarSectionError | None = None

        try:
            summaries = self._build_day_summaries(
                connection,
                user_id=user_id,
                start_date=resolved_date,
                end_date=resolved_date,
                current_local_date=current_local_date,
                current_local_time=current_local_time,
            )
            summary = summaries[0]
            manual_completion_at = self._repository.get_manual_completion_at(
                connection,
                user_id=user_id,
                local_date=resolved_date,
            )
        except (DatabaseUnavailableError, PoolTimeout, OperationalError):
            summary = None
            manual_completion_at = None
            history_error = CalendarSectionError(
                code="CALENDAR_HISTORY_UNAVAILABLE",
                message="Unable to load day summary and history right now. Please try again.",
            )

        try:
            tasks = self._task_service.list_tasks(
                connection,
                user_id=user_id,
                due_date_filter=resolved_date,
            )
        except (DatabaseUnavailableError, PoolTimeout, OperationalError):
            tasks = []
            tasks_error = CalendarSectionError(
                code="CALENDAR_TASKS_UNAVAILABLE",
                message="Unable to load scheduled tasks for this date right now. Please try again.",
            )

        if history_error is not None and tasks_error is not None:
            raise DatabaseUnavailableError()

        return CalendarDayDetailResponse(
            summary=summary,
            timezone=tz_name,
            current_local_date=current_local_date,
            tasks=tasks,
            manual_completion_at=(
                manual_completion_at
                if summary is not None and summary.is_manually_completed
                else None
            ),
            history_error=history_error,
            tasks_error=tasks_error,
        )

    def mark_day_completed(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        target_date: date,
    ) -> CalendarDaySummaryResponse:
        _, _, now_local = self._productivity_service.resolve_timezone_and_today(
            connection,
            user_id=user_id,
        )
        current_local_date = now_local.date()
        current_local_time = now_local.time()

        if target_date > current_local_date:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                error_code="CALENDAR_FUTURE_DATE_NOT_ALLOWED",
                message="Cannot manually complete a future date.",
            )

        try:
            aggregates = self._productivity_repository.get_daily_aggregates(
                connection,
                user_id=user_id,
                start_date=target_date,
                end_date=target_date,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        eligible_tasks = aggregates[0][1] if aggregates else 0
        if eligible_tasks <= 0:
            raise AppError(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                error_code="CALENDAR_NO_ELIGIBLE_TASKS",
                message="Cannot manually complete a date with no scheduled tasks.",
            )

        try:
            self._repository.upsert_manual_completion(
                connection,
                record_id=uuid4(),
                user_id=user_id,
                local_date=target_date,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        return self._build_day_summaries(
            connection,
            user_id=user_id,
            start_date=target_date,
            end_date=target_date,
            current_local_date=current_local_date,
            current_local_time=current_local_time,
        )[0]

    def undo_manual_completion(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        target_date: date,
    ) -> CalendarDaySummaryResponse:
        _, _, now_local = self._productivity_service.resolve_timezone_and_today(
            connection,
            user_id=user_id,
        )
        current_local_date = now_local.date()
        current_local_time = now_local.time()

        try:
            self._repository.delete_manual_completion(
                connection,
                user_id=user_id,
                local_date=target_date,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        return self._build_day_summaries(
            connection,
            user_id=user_id,
            start_date=target_date,
            end_date=target_date,
            current_local_date=current_local_date,
            current_local_time=current_local_time,
        )[0]

    def _build_day_summaries(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        start_date: date,
        end_date: date,
        current_local_date: date,
        current_local_time,
    ) -> list[CalendarDaySummaryResponse]:
        try:
            aggregates = self._productivity_repository.get_daily_aggregates(
                connection,
                user_id=user_id,
                start_date=start_date,
                end_date=end_date,
            )
            manual_map = self._repository.get_manual_completions_map(
                connection,
                user_id=user_id,
                start_date=start_date,
                end_date=end_date,
            )
            today_overdue = 0
            if start_date <= current_local_date <= end_date:
                today_overdue = self._repository.get_current_day_overdue_count(
                    connection,
                    user_id=user_id,
                    current_local_date=current_local_date,
                    current_local_time=current_local_time,
                )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        by_day = {day: (eligible, completed) for day, eligible, completed in aggregates}
        total_days = (end_date - start_date).days + 1
        summaries: list[CalendarDaySummaryResponse] = []

        for offset in range(total_days):
            day = start_date + timedelta(days=offset)
            eligible, completed = by_day.get(day, (0, 0))
            pending = max(0, eligible - completed)

            if day < current_local_date:
                overdue = pending
            elif day == current_local_date:
                overdue = today_overdue
            else:
                overdue = 0

            has_manual = day in manual_map
            status_value, pct, is_manual, source = self._resolve_day_state(
                target_date=day,
                current_local_date=current_local_date,
                eligible=eligible,
                completed=completed,
                has_manual=has_manual,
            )

            summaries.append(
                CalendarDaySummaryResponse(
                    date=day,
                    status=status_value,
                    completion_percentage=pct,
                    total_tasks=eligible,
                    completed_tasks=completed,
                    pending_tasks=pending,
                    overdue_tasks=overdue,
                    is_manually_completed=is_manual,
                    completion_source=source,
                    is_current_day=(day == current_local_date),
                )
            )

        return summaries

    def _resolve_day_state(
        self,
        *,
        target_date: date,
        current_local_date: date,
        eligible: int,
        completed: int,
        has_manual: bool,
    ) -> tuple[CalendarDayStatus, int | None, bool, CompletionSource]:
        if eligible <= 0:
            return "no_scheduled_tasks", None, False, "none"

        pct = self._productivity_service.calculate_completion_percentage(
            completed=completed,
            eligible=eligible,
        )

        if has_manual:
            return "completed", pct, True, "manual"

        if self._productivity_service.is_productive_day(
            completed=completed,
            eligible=eligible,
        ):
            return "completed", pct, False, "automatic"

        if target_date < current_local_date:
            return "missed", pct, False, "none"

        if completed == 0:
            return "pending", 0, False, "none"

        return "partial", pct, False, "none"
