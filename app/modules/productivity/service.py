from datetime import UTC, date, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from psycopg import Connection, OperationalError
from psycopg_pool import PoolTimeout

from app.core.exceptions import DatabaseUnavailableError
from app.modules.productivity.repository import ProductivityRepository
from app.modules.productivity.schemas import (
    DailyProductivityPoint,
    HeatmapDayResponse,
    ProductivityOverviewResponse,
    StreakSummaryResponse,
    WeeklyProductivityResponse,
)

_DAY_LABELS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


class ProductivityService:
    def __init__(
        self,
        repository: ProductivityRepository | None = None,
    ) -> None:
        self._repository = repository or ProductivityRepository()

    def resolve_timezone_and_today(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> tuple[str, ZoneInfo, datetime]:
        try:
            tz_name = self._repository.get_user_timezone(
                connection,
                user_id=user_id,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        try:
            tz = ZoneInfo(tz_name)
        except ZoneInfoNotFoundError:
            tz_name = "Asia/Kolkata"
            tz = ZoneInfo(tz_name)

        now_local = datetime.now(UTC).astimezone(tz)
        return tz_name, tz, now_local

    @staticmethod
    def calculate_completion_percentage(
        *,
        completed: int,
        eligible: int,
    ) -> int:
        if eligible <= 0:
            return 0
        return round((completed / eligible) * 100)

    @staticmethod
    def is_productive_day(*, completed: int, eligible: int) -> bool:
        if eligible <= 0:
            return False
        return completed * 100 >= eligible * 80

    def compute_streaks(
        self,
        aggregates: list[tuple[date, int, int]],
        *,
        current_local_date: date,
    ) -> StreakSummaryResponse:
        longest_streak = 0
        total_productive_days = 0
        running = 0
        past_running = 0

        for day, eligible, completed in aggregates:
            if day > current_local_date or eligible <= 0:
                continue

            productive = self.is_productive_day(
                completed=completed,
                eligible=eligible,
            )
            if productive:
                total_productive_days += 1
                running += 1
                if running > longest_streak:
                    longest_streak = running
                if day < current_local_date:
                    past_running += 1
                else:
                    past_running = running
            else:
                if day < current_local_date:
                    running = 0
                    past_running = 0

        return StreakSummaryResponse(
            current_streak=past_running,
            longest_streak=longest_streak,
            total_productive_days=total_productive_days,
        )

    def build_weekly_summary(
        self,
        aggregates: list[tuple[date, int, int]],
        *,
        selected_date: date,
    ) -> WeeklyProductivityResponse:
        week_start = selected_date - timedelta(days=selected_date.weekday())
        week_end = week_start + timedelta(days=6)
        prev_week_start = week_start - timedelta(days=7)
        prev_week_end = week_start - timedelta(days=1)

        by_day = {day: (eligible, completed) for day, eligible, completed in aggregates}

        days: list[DailyProductivityPoint] = []
        week_eligible = 0
        week_completed = 0
        for offset in range(7):
            current_day = week_start + timedelta(days=offset)
            eligible, completed = by_day.get(current_day, (0, 0))
            week_eligible += eligible
            week_completed += completed
            pct = (
                self.calculate_completion_percentage(
                    completed=completed,
                    eligible=eligible,
                )
                if eligible > 0
                else None
            )
            days.append(
                DailyProductivityPoint(
                    date=current_day,
                    day_label=_DAY_LABELS[offset],
                    eligible_tasks=eligible,
                    completed_tasks=completed,
                    completion_percentage=pct,
                    is_productive=self.is_productive_day(
                        completed=completed,
                        eligible=eligible,
                    ),
                )
            )

        prev_eligible = 0
        prev_completed = 0
        for day, eligible, completed in aggregates:
            if prev_week_start <= day <= prev_week_end:
                prev_eligible += eligible
                prev_completed += completed

        weekly_pct = self.calculate_completion_percentage(
            completed=week_completed,
            eligible=week_eligible,
        )
        prev_pct: int | None = (
            self.calculate_completion_percentage(
                completed=prev_completed,
                eligible=prev_eligible,
            )
            if prev_eligible > 0
            else None
        )
        delta_pct: int | None = (
            weekly_pct - prev_pct
            if prev_pct is not None and week_eligible > 0
            else None
        )

        return WeeklyProductivityResponse(
            week_start=week_start,
            week_end=week_end,
            eligible_tasks=week_eligible,
            completed_tasks=week_completed,
            completion_percentage=weekly_pct,
            previous_week_percentage=prev_pct,
            delta_percentage=delta_pct,
            days=days,
        )

    def get_weekly_summary(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        selected_date: date | None = None,
    ) -> WeeklyProductivityResponse:
        _, _, now_local = self.resolve_timezone_and_today(
            connection,
            user_id=user_id,
        )
        target_date = selected_date or now_local.date()
        week_start = target_date - timedelta(days=target_date.weekday())
        prev_week_start = week_start - timedelta(days=7)
        week_end = week_start + timedelta(days=6)

        try:
            aggregates = self._repository.get_daily_aggregates(
                connection,
                user_id=user_id,
                start_date=prev_week_start,
                end_date=week_end,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        return self.build_weekly_summary(aggregates, selected_date=target_date)

    def get_streaks(
        self,
        connection: Connection,
        *,
        user_id: UUID,
    ) -> StreakSummaryResponse:
        _, _, now_local = self.resolve_timezone_and_today(
            connection,
            user_id=user_id,
        )
        current_local_date = now_local.date()
        try:
            aggregates = self._repository.get_daily_aggregates(
                connection,
                user_id=user_id,
                end_date=current_local_date,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        return self.compute_streaks(
            aggregates,
            current_local_date=current_local_date,
        )

    def get_overview(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        selected_date: date | None = None,
    ) -> ProductivityOverviewResponse:
        tz_name, _, now_local = self.resolve_timezone_and_today(
            connection,
            user_id=user_id,
        )
        current_local_date = now_local.date()
        target_date = selected_date or current_local_date

        try:
            aggregates = self._repository.get_daily_aggregates(
                connection,
                user_id=user_id,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        by_day = {day: (eligible, completed) for day, eligible, completed in aggregates}
        daily_eligible, daily_completed = by_day.get(target_date, (0, 0))
        daily_pct = self.calculate_completion_percentage(
            completed=daily_completed,
            eligible=daily_eligible,
        )
        weekly = self.build_weekly_summary(aggregates, selected_date=target_date)

        month_eligible = 0
        month_completed = 0
        for day, eligible, completed in aggregates:
            if day.year == target_date.year and day.month == target_date.month:
                month_eligible += eligible
                month_completed += completed
        monthly_score = self.calculate_completion_percentage(
            completed=month_completed,
            eligible=month_eligible,
        )
        streaks = self.compute_streaks(
            aggregates,
            current_local_date=current_local_date,
        )

        return ProductivityOverviewResponse(
            date=target_date,
            timezone=tz_name,
            daily_eligible_tasks=daily_eligible,
            daily_completed_tasks=daily_completed,
            daily_completion_percentage=daily_pct,
            weekly_score=weekly.completion_percentage,
            monthly_score=monthly_score,
            streaks=streaks,
        )

    def get_heatmap(
        self,
        connection: Connection,
        *,
        user_id: UUID,
        start_date: date,
        end_date: date,
    ) -> list[HeatmapDayResponse]:
        try:
            aggregates = self._repository.get_daily_aggregates(
                connection,
                user_id=user_id,
                start_date=start_date,
                end_date=end_date,
            )
        except (PoolTimeout, OperationalError) as exc:
            raise DatabaseUnavailableError() from exc

        return [
            HeatmapDayResponse(
                date=day,
                eligible_tasks=eligible,
                completed_tasks=completed,
                completion_percentage=(
                    self.calculate_completion_percentage(
                        completed=completed,
                        eligible=eligible,
                    )
                    if eligible > 0
                    else None
                ),
                is_productive=self.is_productive_day(
                    completed=completed,
                    eligible=eligible,
                ),
            )
            for day, eligible, completed in aggregates
        ]
