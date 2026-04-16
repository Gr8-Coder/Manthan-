from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_session
from ..schemas import DashboardOverviewResponse
from ..services.analytics import build_dashboard_overview

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/overview", response_model=DashboardOverviewResponse)
def get_dashboard_overview(session: Session = Depends(get_session)) -> DashboardOverviewResponse:
    payload = build_dashboard_overview(session)
    return DashboardOverviewResponse(**payload)

