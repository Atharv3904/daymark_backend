from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from psycopg import Connection

from app.core.database import get_db_connection
from app.core.security import get_current_user_id
from app.modules.dashboard.schemas import DashboardResponse
from app.modules.dashboard.service import DashboardService

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


def get_dashboard_service() -> DashboardService:
    return DashboardService()


@router.get(
    "",
    response_model=DashboardResponse,
    status_code=status.HTTP_200_OK,
)
def get_dashboard(
    selected_date: date | None = Query(default=None, alias="date"),
    user_id: UUID = Depends(get_current_user_id),
    connection: Connection = Depends(get_db_connection),
    service: DashboardService = Depends(get_dashboard_service),
) -> DashboardResponse:
    return service.get_dashboard(
        connection,
        user_id=user_id,
        selected_date=selected_date,
    )
