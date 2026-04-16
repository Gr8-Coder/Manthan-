from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class MetricCard(BaseModel):
    label: str
    value: str
    delta: str
    helper: str
    tone: str


class FunnelStageItem(BaseModel):
    stage: str
    count: int
    conversion: float


class CampaignPerformanceItem(BaseModel):
    name: str
    channel: str
    contacts: int
    openRate: float
    replyRate: float
    meetingRate: float


class CityCoverageItem(BaseModel):
    city: str
    targetDistributors: int
    engagedDistributors: int
    meetings: int


class BreakdownItem(BaseModel):
    label: str
    value: int


class ActionItem(BaseModel):
    title: str
    owner: str
    deadline: str
    reason: str
    priority: str


class MeetingSummaryItem(BaseModel):
    title: str
    account: str
    summary: str
    nextStep: str
    urgency: str
    buyingSignal: bool


class SignalInsightItem(BaseModel):
    title: str
    account: str
    signalType: str
    sentiment: str
    evidence: str
    recommendation: str


class DashboardOverviewResponse(BaseModel):
    sourceMode: str
    lastUpdated: datetime
    metrics: list[MetricCard]
    funnel: list[FunnelStageItem]
    campaigns: list[CampaignPerformanceItem]
    cityCoverage: list[CityCoverageItem]
    intents: list[BreakdownItem]
    sentiments: list[BreakdownItem]
    objections: list[str]
    distributorNeeds: list[str]
    actionQueue: list[ActionItem]
    meetings: list[MeetingSummaryItem]
    signalInsights: list[SignalInsightItem]


class OutreachCampaignRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    channel: str
    owner: Optional[str]
    launched_at: Optional[datetime]
    contacts_reached: int
    opens: int
    clicks: int
    replies: int
    meetings_booked: int
    follow_ups_done: int
    notes: Optional[str]


class DistributorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    city: str
    state: Optional[str]
    tier: Optional[str]
    coverage_status: Optional[str]
    primary_contact: Optional[str]
    notes: Optional[str]


class ConversationInsightRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_name: str
    company_name: str
    city: Optional[str]
    channel: Optional[str]
    reply_intent: Optional[str]
    lead_quality: Optional[str]
    sentiment: Optional[str]
    objection: Optional[str]
    distributor_need: Optional[str]
    pain_point: Optional[str]
    meeting_summary: Optional[str]
    next_step: Optional[str]
    urgency: Optional[str]
    buying_signal: Optional[str]
    owner: Optional[str]
    last_touch_at: Optional[datetime]


class MeetingRecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    account_name: str
    city: Optional[str]
    occurred_at: Optional[datetime]
    summary: str
    next_steps: Optional[str]
    urgency: Optional[str]
    action_owner: Optional[str]
    distributor_need: Optional[str]
    sentiment: Optional[str]
    buying_signal: Optional[str]
    note_path: Optional[str]


class UploadBatchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    document_type: Optional[str]
    source: Optional[str]
    status: str
    stored_path: str
    processed_path: Optional[str]
    rows_ingested: int
    notes: Optional[str]
    created_at: datetime
    processed_at: Optional[datetime]
