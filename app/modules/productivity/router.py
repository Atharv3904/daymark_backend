from datetime import date, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from psycopg import Connection

from app.core.database import get_db_connection
from app.core.security import get_current_user_id
from app.modules.productivity.schemas import (
    HeatmapDayResponse,
    ProductivityOverviewResponse,
    StreakSummaryResponse,
    WeeklyProductivityResponse,
)
from app.modules.productivity.service import ProductivityService

router = APIRouter(prefix="/api/v1/productivity", tags=["productivity"])


def get_productivity_service() -> ProductivityService:
    return ProductivityService()


@router.get(
    "/overview",
    response_model=ProductivityOverviewResponse,
    status_code=status.HTTP_200_OK,
)
def get_productivity_overview(
    selected_date: date | None = Query(default=None, alias="date"),
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: ProductivityService = Depends(get_productivity_service),
) -> ProductivityOverviewResponse:
    return service.get_overview(
        connection,
        user_id=user_id,
        selected_date=selected_date,
    )


@router.get(
    "/weekly",
    response_model=WeeklyProductivityResponse,
    status_code=status.HTTP_200_OK,
)
def get_weekly_productivity(
    selected_date: date | None = Query(default=None, alias="date"),
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: ProductivityService = Depends(get_productivity_service),
) -> WeeklyProductivityResponse:
    return service.get_weekly_summary(
        connection,
        user_id=user_id,
        selected_date=selected_date,
    )


@router.get(
    "/streaks",
    response_model=StreakSummaryResponse,
    status_code=status.HTTP_200_OK,
)
def get_productivity_streaks(
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: ProductivityService = Depends(get_productivity_service),
) -> StreakSummaryResponse:
    return service.get_streaks(connection, user_id=user_id)


@router.get(
    "/heatmap",
    response_model=list[HeatmapDayResponse],
    status_code=status.HTTP_200_OK,
)
def get_productivity_heatmap(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: ProductivityService = Depends(get_productivity_service),
) -> list[HeatmapDayResponse]:
    _, _, now_local = service.resolve_timezone_and_today(
        connection,
        user_id=user_id,
    )
    resolved_end = end_date or now_local.date()
    resolved_start = start_date or (resolved_end - timedelta(days=89))
    return service.get_heatmap(
        connection,
        user_id=user_id,
        start_date=resolved_start,
        end_date=resolved_end,
    )
