from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ..database import get_session
from ..models import ConversationInsight, Distributor, MeetingRecord, OutreachCampaign
from ..schemas import (
    ConversationInsightRead,
    DistributorRead,
    MeetingRecordRead,
    OutreachCampaignRead,
)

router = APIRouter(prefix="/api/records", tags=["records"])


@router.get("/campaigns", response_model=list[OutreachCampaignRead])
def list_campaigns(session: Session = Depends(get_session)) -> list[OutreachCampaign]:
    return session.scalars(
        select(OutreachCampaign).order_by(desc(OutreachCampaign.launched_at), desc(OutreachCampaign.id))
    ).all()


@router.get("/distributors", response_model=list[DistributorRead])
def list_distributors(session: Session = Depends(get_session)) -> list[Distributor]:
    return session.scalars(select(Distributor).order_by(Distributor.city, Distributor.name)).all()


@router.get("/insights", response_model=list[ConversationInsightRead])
def list_insights(
    limit: int = Query(default=25, ge=1, le=200),
    session: Session = Depends(get_session),
) -> list[ConversationInsight]:
    return session.scalars(
        select(ConversationInsight).order_by(
            desc(ConversationInsight.last_touch_at), desc(ConversationInsight.id)
        ).limit(limit)
    ).all()


@router.get("/meetings", response_model=list[MeetingRecordRead])
def list_meetings(
    limit: int = Query(default=20, ge=1, le=200),
    session: Session = Depends(get_session),
) -> list[MeetingRecord]:
    return session.scalars(
        select(MeetingRecord).order_by(desc(MeetingRecord.occurred_at), desc(MeetingRecord.id)).limit(limit)
    ).all()

