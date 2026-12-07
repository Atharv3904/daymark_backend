from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Query, status
from psycopg import Connection

from app.core.database import get_db_connection
from app.core.security import get_current_user_id
from app.modules.calendar.schemas import (
    CalendarDayDetailResponse,
    CalendarDaySummaryResponse,
    CalendarMonthResponse,
    CalendarWeekResponse,
)
from app.modules.calendar.service import CalendarService

router = APIRouter(prefix="/api/v1/calendar", tags=["calendar"])


def get_calendar_service() -> CalendarService:
    return CalendarService()


@router.get(
    "/month",
    response_model=CalendarMonthResponse,
    status_code=status.HTTP_200_OK,
)
def get_calendar_month(
    year: int = Query(..., ge=1970, le=2100),
    month: int = Query(..., ge=1, le=12),
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: CalendarService = Depends(get_calendar_service),
) -> CalendarMonthResponse:
    return service.get_month(
        connection,
        user_id=user_id,
        year=year,
        month=month,
    )


@router.get(
    "/week",
    response_model=CalendarWeekResponse,
    status_code=status.HTTP_200_OK,
)
def get_calendar_week(
    target_date: date | None = Query(default=None, alias="date"),
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: CalendarService = Depends(get_calendar_service),
) -> CalendarWeekResponse:
    return service.get_week(
        connection,
        user_id=user_id,
        target_date=target_date,
    )


@router.get(
    "/day",
    response_model=CalendarDayDetailResponse,
    status_code=status.HTTP_200_OK,
)
def get_calendar_day(
    target_date: date | None = Query(default=None, alias="date"),
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: CalendarService = Depends(get_calendar_service),
) -> CalendarDayDetailResponse:
    return service.get_day(
        connection,
        user_id=user_id,
        target_date=target_date,
    )


@router.put(
    "/days/{target_date}/manual-completion",
    response_model=CalendarDaySummaryResponse,
    status_code=status.HTTP_200_OK,
)
def mark_day_completed(
    target_date: date = Path(...),
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: CalendarService = Depends(get_calendar_service),
) -> CalendarDaySummaryResponse:
    return service.mark_day_completed(
        connection,
        user_id=user_id,
        target_date=target_date,
    )


@router.delete(
    "/days/{target_date}/manual-completion",
    response_model=CalendarDaySummaryResponse,
    status_code=status.HTTP_200_OK,
)
def undo_manual_completion(
    target_date: date = Path(...),
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: CalendarService = Depends(get_calendar_service),
) -> CalendarDaySummaryResponse:
    return service.undo_manual_completion(
        connection,
        user_id=user_id,
        target_date=target_date,
    )
