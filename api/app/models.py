from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


def utcnow() -> datetime:
    return datetime.utcnow()


class OutreachCampaign(Base):
    __tablename__ = "outreach_campaigns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    channel: Mapped[str] = mapped_column(String(120), default="Manual Upload")
    owner: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    launched_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    contacts_reached: Mapped[int] = mapped_column(Integer, default=0)
    opens: Mapped[int] = mapped_column(Integer, default=0)
    clicks: Mapped[int] = mapped_column(Integer, default=0)
    replies: Mapped[int] = mapped_column(Integer, default=0)
    meetings_booked: Mapped[int] = mapped_column(Integer, default=0)
    follow_ups_done: Mapped[int] = mapped_column(Integer, default=0)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class Distributor(Base):
    __tablename__ = "distributors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    city: Mapped[str] = mapped_column(String(120), index=True)
    state: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    tier: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    coverage_status: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    primary_contact: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class ConversationInsight(Base):
    __tablename__ = "conversation_insights"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lead_name: Mapped[str] = mapped_column(String(120))
    company_name: Mapped[str] = mapped_column(String(255), index=True)
    city: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    channel: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    reply_intent: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    lead_quality: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    sentiment: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    objection: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    distributor_need: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pain_point: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    meeting_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    next_step: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    urgency: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    buying_signal: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    owner: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    last_touch_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class MeetingRecord(Base):
    __tablename__ = "meeting_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(255))
    account_name: Mapped[str] = mapped_column(String(255), index=True)
    city: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    occurred_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    summary: Mapped[str] = mapped_column(Text)
    next_steps: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    urgency: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    action_owner: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    distributor_need: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sentiment: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    buying_signal: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    note_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class UploadBatch(Base):
    __tablename__ = "upload_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    filename: Mapped[str] = mapped_column(String(255))
    document_type: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    source: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(80), default="stored")
    stored_path: Mapped[str] = mapped_column(String(500))
    processed_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    rows_ingested: Mapped[int] = mapped_column(Integer, default=0)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class ImportedEngagementRecord(Base):
    __tablename__ = "imported_engagement_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    batch_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    source_file: Mapped[str] = mapped_column(String(255), index=True)
    source_system: Mapped[str] = mapped_column(String(80), index=True)
    dataset_type: Mapped[str] = mapped_column(String(120), index=True)
    campaign_label: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    activity_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    contact_email: Mapped[str] = mapped_column(String(255), index=True)
    contact_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    company_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    city: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    state: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    total_sent: Mapped[int] = mapped_column(Integer, default=0)
    total_opens: Mapped[int] = mapped_column(Integer, default=0)
    total_clicks: Mapped[int] = mapped_column(Integer, default=0)
    total_replies: Mapped[int] = mapped_column(Integer, default=0)
    total_bounces: Mapped[int] = mapped_column(Integer, default=0)
    clicked_links_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    most_recent_open: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    most_recent_click: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class ImportedCallRecord(Base):
    __tablename__ = "imported_call_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    batch_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    source_file: Mapped[str] = mapped_column(String(255), index=True)
    source_sheet: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    store_name: Mapped[str] = mapped_column(String(255), index=True)
    contact_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    state: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    corporate: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    primary_remark: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    secondary_remark: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    combined_remark: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    outcome: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    next_step: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    scheduled_for: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
