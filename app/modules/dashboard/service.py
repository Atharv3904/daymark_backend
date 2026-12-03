from datetime import date
from uuid import UUID

from psycopg import Connection

from app.modules.dashboard.repository import DashboardRepository
from app.modules.dashboard.schemas import (
    DashboardDailySummary,
    DashboardResponse,
    DashboardUpcomingTask,
    DashboardUserSummary,
)
from app.modules.productivity.service import ProductivityService
from app.modules.profile.service import ProfileService
from app.modules.task.service import TaskService


class DashboardService:
    def __init__(
        self,
        repository: DashboardRepository | None = None,
        profile_service: ProfileService | None = None,
        task_service: TaskService | None = None,
        productivity_service: ProductivityService | None = None,
    ) -> None:
        self._repository = repository or DashboardRepository()
        self._profile_service = profile_service or ProfileService()
        self._task_service = task_service or TaskService()
        self._productivity_service = (
            productivity_service or ProductivityService()
        )

    def get_dashboard(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        selected_date: date | None = None,
    ) -> DashboardResponse:
        profile = self._profile_service.get_profile(
            connection,
            user_id=user_id,
        )
        tz_name, _, now_local = (
            self._productivity_service.resolve_timezone_and_today(
                connection,
                user_id=user_id,
            )
        )
        current_local_date = now_local.date()
        current_local_time = now_local.time()
        target_date = selected_date or current_local_date

        total_tasks, completed_tasks, pending_tasks, overdue_tasks = (
            self._task_service.get_daily_task_counts(
                connection,
                user_id=user_id,
                selected_date=target_date,
                current_local_date=current_local_date,
                current_local_time=current_local_time,
            )
        )
        completion_percentage = (
            self._productivity_service.calculate_completion_percentage(
                completed=completed_tasks,
                eligible=total_tasks,
            )
        )
        weekly_summary = self._productivity_service.get_weekly_summary(
            connection,
            user_id=user_id,
            selected_date=target_date,
        )
        streaks = self._productivity_service.get_streaks(
            connection,
            user_id=user_id,
        )
        upcoming_raw = self._task_service.get_upcoming_tasks(
            connection,
            user_id=user_id,
            selected_date=target_date,
            current_local_date=current_local_date,
            current_local_time=current_local_time,
            limit=5,
        )

        return DashboardResponse(
            selected_date=target_date,
            current_local_date=current_local_date,
            timezone=tz_name,
            user=DashboardUserSummary(
                full_name=profile.full_name,
                profile_photo_url=profile.profile_photo_url,
                timezone=tz_name,
            ),
            daily_summary=DashboardDailySummary(
                total_tasks=total_tasks,
                completed_tasks=completed_tasks,
                pending_tasks=pending_tasks,
                overdue_tasks=overdue_tasks,
                completion_percentage=completion_percentage,
            ),
            weekly_summary=weekly_summary,
            streaks=streaks,
            upcoming_tasks=[
                DashboardUpcomingTask(
                    id=task.id,
                    title=task.title,
                    due_date=task.due_date,  # type: ignore[arg-type]
                    start_time=task.start_time,
                    end_time=task.end_time,
                    priority=task.priority,
                    status=task.status,
                    category_name=task.category_name,
                )
                for task in upcoming_raw
                if task.due_date is not None
            ],
        )
