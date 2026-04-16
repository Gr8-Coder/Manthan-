from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import pandas as pd
from sqlalchemy import delete, select

from ..config import settings
from ..database import SessionLocal
from ..models import (
    ConversationInsight,
    Distributor,
    ImportedCallRecord,
    ImportedEngagementRecord,
    MeetingRecord,
    OutreachCampaign,
    UploadBatch,
)

NORMALIZED_FIELDS = {
    "campaigns": {
        "name": {"name", "campaign", "campaign_name"},
        "channel": {"channel", "source"},
        "owner": {"owner", "campaign_owner"},
        "launched_at": {"launched_at", "launch_date", "date"},
        "contacts_reached": {"contacts_reached", "reached", "contacts"},
        "opens": {"opens", "opened"},
        "clicks": {"clicks", "clicked"},
        "replies": {"replies", "replied"},
        "meetings_booked": {"meetings_booked", "meetings", "booked_meetings"},
        "follow_ups_done": {"follow_ups_done", "follow_ups", "follow_up_done"},
        "notes": {"notes", "summary"},
    },
    "distributors": {
        "name": {"name", "distributor", "distributor_name", "company_name"},
        "city": {"city", "location"},
        "state": {"state", "region"},
        "tier": {"tier", "priority"},
        "coverage_status": {"coverage_status", "status"},
        "primary_contact": {"primary_contact", "contact", "owner"},
        "notes": {"notes", "remarks"},
    },
    "insights": {
        "lead_name": {"lead_name", "contact_name", "name"},
        "company_name": {"company_name", "company", "account_name", "distributor_name"},
        "city": {"city", "location"},
        "channel": {"channel", "source"},
        "reply_intent": {"reply_intent", "intent"},
        "lead_quality": {"lead_quality", "quality"},
        "sentiment": {"sentiment"},
        "objection": {"objection", "objections"},
        "distributor_need": {"distributor_need", "need", "needs"},
        "pain_point": {"pain_point", "pain_points"},
        "meeting_summary": {"meeting_summary", "summary", "call_summary"},
        "next_step": {"next_step", "next_steps", "action"},
        "urgency": {"urgency", "priority"},
        "buying_signal": {"buying_signal", "buying_signals"},
        "owner": {"owner"},
        "last_touch_at": {"last_touch_at", "updated_at", "date"},
    },
}

GMASS_OPEN_COLUMNS = {"emailaddress", "mostrecentopen", "numberofopens"}
ZOHO_OPEN_COLUMNS = {"contact_email", "company_name", "total_open_count"}
ZOHO_CLICK_COLUMNS = {"contact_email", "company_name", "campaign_clicked_time", "total_click_count"}
WORKBOOK_SENTINELS = {
    "jr professionals2803",
    "st calling - distirbutors respo",
    "ap mh calling",
    "25 march 2026 distributor",
    "26 march 2026 distributor",
}


def _normalize(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _as_text(value: object) -> Optional[str]:
    if value is None:
        return None
    if pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


def _as_int(value: object) -> int:
    text = _as_text(value)
    if not text:
        return 0
    try:
        return int(float(text))
    except ValueError:
        return 0


def _as_datetime(value: object) -> Optional[datetime]:
    if value is None or pd.isna(value):
        return None
    parsed = pd.to_datetime(value, errors="coerce", dayfirst=True)
    if pd.isna(parsed):
        return None
    return parsed.to_pydatetime()


def _first_non_empty(values: list[object]) -> Optional[str]:
    for value in values:
        text = _as_text(value)
        if text:
            return text
    return None


def _serialize_json(value: Any) -> Optional[str]:
    if value in (None, [], {}, ""):
        return None
    return json.dumps(value, ensure_ascii=True)


def _parse_date_from_label(label: str, fallback_year: Optional[int] = None) -> Optional[datetime]:
    parsed = pd.to_datetime(label, errors="coerce", dayfirst=True)
    if not pd.isna(parsed):
        return parsed.to_pydatetime()

    compact = re.search(r"(?<!\d)(\d{2})(\d{2})(?!\d)", label)
    if compact:
        year = fallback_year or datetime.utcnow().year
        day = int(compact.group(1))
        month = int(compact.group(2))
        try:
            return datetime(year, month, day)
        except ValueError:
            return None
    return None


def _extract_year(label: str) -> int:
    match = re.search(r"(20\d{2})", label)
    if match:
        return int(match.group(1))
    return datetime.utcnow().year


def _friendly_campaign_label(filename: str, fallback: str) -> str:
    match = re.search(r"GMass-Report-(\d+)", filename, re.IGNORECASE)
    if match:
        return f"GMass Report {match.group(1)}"

    lower = filename.lower()
    if "click" in lower:
        return "Zoho Click Export"
    if "open" in lower:
        return "Zoho Open Export"
    return fallback


def _save_preview(dataframe: pd.DataFrame, batch_id: int) -> str:
    preview_path = settings.processed_dir / f"upload-{batch_id}-preview.json"
    payload = dataframe.head(25).fillna("").to_dict(orient="records")
    preview_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(preview_path)


def _save_summary_preview(batch_id: int, payload: dict[str, Any]) -> str:
    preview_path = settings.processed_dir / f"upload-{batch_id}-summary.json"
    preview_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(preview_path)


def _build_column_map(columns: list[str], dataset: str) -> dict[str, str]:
    normalized_columns = {_normalize(column): column for column in columns}
    column_map: dict[str, str] = {}
    for canonical_name, aliases in NORMALIZED_FIELDS[dataset].items():
        for alias in aliases:
            if alias in normalized_columns:
                column_map[canonical_name] = normalized_columns[alias]
                break
    return column_map


def _detect_dataset(columns: list[str], suffix: str) -> str:
    if suffix in {".txt", ".md"}:
        return "notes"

    normalized = {_normalize(column) for column in columns}
    if GMASS_OPEN_COLUMNS.issubset(normalized):
        return "gmass_opens"
    if ZOHO_CLICK_COLUMNS.issubset(normalized):
        return "zoho_clicks"
    if ZOHO_OPEN_COLUMNS.issubset(normalized):
        return "zoho_opens"

    scores = {}
    for dataset, fields in NORMALIZED_FIELDS.items():
        score = 0
        for aliases in fields.values():
            if normalized.intersection(aliases):
                score += 1
        scores[dataset] = score

    dataset = max(scores, key=scores.get)
    return dataset if scores[dataset] > 0 else "unknown"


def _detect_workbook(stored_path: Path) -> tuple[str, pd.ExcelFile]:
    workbook = pd.ExcelFile(stored_path)
    normalized_sheet_names = {_normalize(sheet) for sheet in workbook.sheet_names}
    if normalized_sheet_names.intersection({_normalize(name) for name in WORKBOOK_SENTINELS}):
        return "reporting_workbook", workbook
    return "generic_workbook", workbook


def _clear_existing_source_records(session, source_file: str) -> None:
    session.execute(
        delete(ImportedEngagementRecord).where(ImportedEngagementRecord.source_file == source_file)
    )
    session.execute(delete(ImportedCallRecord).where(ImportedCallRecord.source_file == source_file))


def _classify_call_record(primary: Optional[str], secondary: Optional[str]) -> tuple[str, str, Optional[str]]:
    combined = " | ".join(part for part in [primary, secondary] if part)
    lowered = combined.lower()

    meeting_keywords = [
        "gmeet",
        "g meet",
        "want to meet",
        "want to gmeet",
        "want to keep a gmeet",
        "meeting scheduled",
        "meeting set",
        "scheduled a meeting",
        "want to schedule meet",
        "meeting at",
        "meeting on",
        "meet today",
        "meet on",
        "meet at",
        "week meeting",
    ]

    if any(keyword in lowered for keyword in meeting_keywords):
        return "meeting_requested", "Confirm meeting slot and share agenda.", combined or None
    if "working with" in lowered or "other guys" in lowered or "hdfc" in lowered:
        return "competitor_locked", "Capture competitor context and revisit later.", None
    if ("not interested" in lowered or "not intrested" in lowered) and (
        "call after" in lowered or "call back" in lowered or "callback" in lowered or "after april" in lowered
    ):
        return "follow_up", "Respect the cooldown window, then retry with a sharper value proposition.", combined or None
    if "not interested" in lowered or "not intrested" in lowered:
        return "not_interested", "Move to nurture list unless the territory needs a retry.", None
    if "invalid" in lowered or "services are not present" in lowered:
        return "data_issue", "Verify contact quality or outlet fit before retrying.", None
    if (
        "call after" in lowered
        or "call back" in lowered
        or "callback" in lowered
        or "repeat" in lowered
        or "after april" in lowered
        or "after 1 hour" in lowered
    ):
        return "follow_up", combined or "Retry the account at the requested time.", combined or None
    if (
        "not picked" in lowered
        or "busy" in lowered
        or "voice mail" in lowered
        or "call disconnected" in lowered
        or "forwarded" in lowered
    ):
        return "no_connect", "Retry with a time-bound callback.", None
    if combined:
        return "review", combined, None
    return "review", "Inspect the record manually.", None


def _ingest_campaigns(batch: UploadBatch, dataframe: pd.DataFrame) -> int:
    column_map = _build_column_map(dataframe.columns.tolist(), "campaigns")
    created = 0

    with SessionLocal() as session:
        for row in dataframe.to_dict(orient="records"):
            name = _as_text(row.get(column_map.get("name", "")))
            contacts = _as_int(row.get(column_map.get("contacts_reached", "")))
            if not name:
                continue

            campaign = OutreachCampaign(
                name=name,
                channel=_as_text(row.get(column_map.get("channel", ""))) or "Manual Upload",
                owner=_as_text(row.get(column_map.get("owner", ""))),
                launched_at=_as_datetime(row.get(column_map.get("launched_at", ""))),
                contacts_reached=contacts,
                opens=_as_int(row.get(column_map.get("opens", ""))),
                clicks=_as_int(row.get(column_map.get("clicks", ""))),
                replies=_as_int(row.get(column_map.get("replies", ""))),
                meetings_booked=_as_int(row.get(column_map.get("meetings_booked", ""))),
                follow_ups_done=_as_int(row.get(column_map.get("follow_ups_done", ""))),
                notes=_as_text(row.get(column_map.get("notes", ""))),
            )
            session.add(campaign)
            created += 1

        batch_row = session.get(UploadBatch, batch.id)
        if batch_row:
            batch_row.rows_ingested = created
            batch_row.status = "completed"
            batch_row.document_type = "campaigns"
            batch_row.processed_at = datetime.utcnow()
        session.commit()

    return created


def _ingest_distributors(batch: UploadBatch, dataframe: pd.DataFrame) -> int:
    column_map = _build_column_map(dataframe.columns.tolist(), "distributors")
    created = 0

    with SessionLocal() as session:
        for row in dataframe.to_dict(orient="records"):
            name = _as_text(row.get(column_map.get("name", "")))
            city = _as_text(row.get(column_map.get("city", "")))
            if not name or not city:
                continue

            distributor = Distributor(
                name=name,
                city=city,
                state=_as_text(row.get(column_map.get("state", ""))),
                tier=_as_text(row.get(column_map.get("tier", ""))),
                coverage_status=_as_text(row.get(column_map.get("coverage_status", ""))),
                primary_contact=_as_text(row.get(column_map.get("primary_contact", ""))),
                notes=_as_text(row.get(column_map.get("notes", ""))),
            )
            session.add(distributor)
            created += 1

        batch_row = session.get(UploadBatch, batch.id)
        if batch_row:
            batch_row.rows_ingested = created
            batch_row.status = "completed"
            batch_row.document_type = "distributors"
            batch_row.processed_at = datetime.utcnow()
        session.commit()

    return created


def _ingest_insights(batch: UploadBatch, dataframe: pd.DataFrame) -> int:
    column_map = _build_column_map(dataframe.columns.tolist(), "insights")
    created = 0

    with SessionLocal() as session:
        for row in dataframe.to_dict(orient="records"):
            lead_name = _as_text(row.get(column_map.get("lead_name", ""))) or "Unknown Contact"
            company_name = _as_text(row.get(column_map.get("company_name", "")))
            if not company_name:
                continue

            insight = ConversationInsight(
                lead_name=lead_name,
                company_name=company_name,
                city=_as_text(row.get(column_map.get("city", ""))),
                channel=_as_text(row.get(column_map.get("channel", ""))),
                reply_intent=_as_text(row.get(column_map.get("reply_intent", ""))),
                lead_quality=_as_text(row.get(column_map.get("lead_quality", ""))),
                sentiment=_as_text(row.get(column_map.get("sentiment", ""))),
                objection=_as_text(row.get(column_map.get("objection", ""))),
                distributor_need=_as_text(row.get(column_map.get("distributor_need", ""))),
                pain_point=_as_text(row.get(column_map.get("pain_point", ""))),
                meeting_summary=_as_text(row.get(column_map.get("meeting_summary", ""))),
                next_step=_as_text(row.get(column_map.get("next_step", ""))),
                urgency=_as_text(row.get(column_map.get("urgency", ""))),
                buying_signal=_as_text(row.get(column_map.get("buying_signal", ""))),
                owner=_as_text(row.get(column_map.get("owner", ""))),
                last_touch_at=_as_datetime(row.get(column_map.get("last_touch_at", ""))),
            )
            session.add(insight)
            created += 1

        batch_row = session.get(UploadBatch, batch.id)
        if batch_row:
            batch_row.rows_ingested = created
            batch_row.status = "completed"
            batch_row.document_type = "insights"
            batch_row.processed_at = datetime.utcnow()
        session.commit()

    return created


def _ingest_note(batch: UploadBatch) -> int:
    note_path = Path(batch.stored_path)
    content = note_path.read_text(encoding="utf-8", errors="ignore")
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    summary = " ".join(lines[:3]) if lines else "Uploaded note with no visible content."
    next_step = next(
        (
            line.split(":", 1)[1].strip()
            for line in lines
            if line.lower().startswith("next") and ":" in line
        ),
        "Review note and capture structured next steps.",
    )

    with SessionLocal() as session:
        meeting = MeetingRecord(
            title=note_path.stem.replace("-", " ").title(),
            account_name="Uploaded note",
            city=None,
            occurred_at=datetime.utcnow(),
            summary=summary,
            next_steps=next_step,
            urgency="Medium",
            action_owner="Ops",
            distributor_need=None,
            sentiment="Neutral",
            buying_signal=None,
            note_path=str(note_path),
        )
        session.add(meeting)
        batch_row = session.get(UploadBatch, batch.id)
        if batch_row:
            batch_row.rows_ingested = 1
            batch_row.status = "completed"
            batch_row.document_type = "notes"
            batch_row.processed_at = datetime.utcnow()
        session.commit()
    return 1


def _ingest_gmass_opens(batch: UploadBatch, dataframe: pd.DataFrame) -> int:
    grouped = (
        dataframe.groupby("EmailAddress", dropna=False)
        .agg(
            NumberOfOpens=("NumberOfOpens", "sum"),
            MostRecentOpen=("MostRecentOpen", "max"),
        )
        .reset_index()
    )

    with SessionLocal() as session:
        _clear_existing_source_records(session, batch.filename)
        created = 0
        for row in grouped.to_dict(orient="records"):
            email = _as_text(row.get("EmailAddress"))
            if not email:
                continue

            session.add(
                ImportedEngagementRecord(
                    batch_id=batch.id,
                    source_file=batch.filename,
                    source_system="GMass",
                    dataset_type="gmass_opens",
                    campaign_label=_friendly_campaign_label(batch.filename, "GMass Open Export"),
                    activity_date=_as_datetime(row.get("MostRecentOpen")),
                    contact_email=email,
                    total_opens=_as_int(row.get("NumberOfOpens")),
                    most_recent_open=_as_datetime(row.get("MostRecentOpen")),
                )
            )
            created += 1

        batch_row = session.get(UploadBatch, batch.id)
        if batch_row:
            batch_row.rows_ingested = created
            batch_row.status = "completed"
            batch_row.document_type = "gmass_opens"
            batch_row.processed_path = _save_preview(dataframe, batch.id)
            batch_row.notes = f"Imported {created} GMass engagement records."
            batch_row.processed_at = datetime.utcnow()
        session.commit()
    return created


def _ingest_zoho_opens(batch: UploadBatch, dataframe: pd.DataFrame) -> int:
    records: list[dict[str, Any]] = []
    for email, group in dataframe.groupby("Contact Email", dropna=False):
        email_text = _as_text(email)
        if not email_text:
            continue
        records.append(
            {
                "email": email_text,
                "name": _first_non_empty(
                    [
                        " ".join(
                            part
                            for part in [
                                _as_text(group["First Name"].iloc[0]) or "",
                                _as_text(group["Last Name"].iloc[0]) or "",
                            ]
                            if part
                        ),
                        _as_text(group["First Name"].iloc[0]),
                    ]
                ),
                "company_name": _first_non_empty(group["Company Name"].tolist()),
                "city": _first_non_empty(group["City"].tolist()),
                "state": _first_non_empty(group["State"].tolist()),
                "phone": _first_non_empty(group["Phone"].tolist()),
                "total_opens": int(group["TOTAL OPEN COUNT"].fillna(0).max()),
            }
        )

    with SessionLocal() as session:
        _clear_existing_source_records(session, batch.filename)
        created = 0
        for record in records:
            session.add(
                ImportedEngagementRecord(
                    batch_id=batch.id,
                    source_file=batch.filename,
                    source_system="Zoho",
                    dataset_type="zoho_opens",
                    campaign_label=_friendly_campaign_label(batch.filename, "Zoho Open Export"),
                    activity_date=_parse_date_from_label(batch.filename, _extract_year(batch.filename)),
                    contact_email=record["email"],
                    contact_name=record["name"],
                    company_name=record["company_name"],
                    city=record["city"],
                    state=record["state"],
                    phone=record["phone"],
                    total_opens=record["total_opens"],
                )
            )
            created += 1

        batch_row = session.get(UploadBatch, batch.id)
        if batch_row:
            batch_row.rows_ingested = created
            batch_row.status = "completed"
            batch_row.document_type = "zoho_opens"
            batch_row.processed_path = _save_preview(dataframe, batch.id)
            batch_row.notes = f"Imported {created} Zoho open summary records."
            batch_row.processed_at = datetime.utcnow()
        session.commit()
    return created


def _ingest_zoho_clicks(batch: UploadBatch, dataframe: pd.DataFrame) -> int:
    records: list[dict[str, Any]] = []
    for email, group in dataframe.groupby("Contact Email", dropna=False):
        email_text = _as_text(email)
        if not email_text:
            continue
        links = sorted(
            {
                link
                for link in group["Clicked Links"].dropna().astype(str).tolist()
                if link.strip()
            }
        )
        records.append(
            {
                "email": email_text,
                "name": _first_non_empty(
                    [
                        " ".join(
                            part
                            for part in [
                                _as_text(group["First Name"].iloc[0]) or "",
                                _as_text(group["Last Name"].iloc[0]) or "",
                            ]
                            if part
                        ),
                        _as_text(group["First Name"].iloc[0]),
                    ]
                ),
                "company_name": _first_non_empty(group["Company Name"].tolist()),
                "city": _first_non_empty(group["City"].tolist()),
                "state": _first_non_empty(group["State"].tolist()),
                "phone": _first_non_empty(group["Phone"].tolist()),
                "total_clicks": int(group["TOTAL CLICK COUNT"].fillna(0).max()),
                "clicked_links": links,
                "most_recent_click": _as_datetime(group["Campaign clicked time"].max()),
            }
        )

    with SessionLocal() as session:
        _clear_existing_source_records(session, batch.filename)
        created = 0
        for record in records:
            session.add(
                ImportedEngagementRecord(
                    batch_id=batch.id,
                    source_file=batch.filename,
                    source_system="Zoho",
                    dataset_type="zoho_clicks",
                    campaign_label=_friendly_campaign_label(batch.filename, "Zoho Click Export"),
                    activity_date=record["most_recent_click"]
                    or _parse_date_from_label(batch.filename, _extract_year(batch.filename)),
                    contact_email=record["email"],
                    contact_name=record["name"],
                    company_name=record["company_name"],
                    city=record["city"],
                    state=record["state"],
                    phone=record["phone"],
                    total_clicks=record["total_clicks"],
                    clicked_links_json=_serialize_json(record["clicked_links"]),
                    most_recent_click=record["most_recent_click"],
                )
            )
            created += 1

        batch_row = session.get(UploadBatch, batch.id)
        if batch_row:
            batch_row.rows_ingested = created
            batch_row.status = "completed"
            batch_row.document_type = "zoho_clicks"
            batch_row.processed_path = _save_preview(dataframe, batch.id)
            batch_row.notes = f"Imported {created} Zoho click summary records."
            batch_row.processed_at = datetime.utcnow()
        session.commit()
    return created


def _import_jr_professionals(session, workbook: pd.ExcelFile, batch: UploadBatch) -> int:
    sheet_name = "Jr Professionals2803"
    if sheet_name not in workbook.sheet_names:
        return 0

    dataframe = workbook.parse(sheet_name, header=[0, 1])
    flattened_columns = []
    for left, right in dataframe.columns:
        left_text = "" if pd.isna(left) else str(left).strip()
        right_text = "" if pd.isna(right) else str(right).strip()
        flattened_columns.append(" | ".join(part for part in [left_text, right_text] if part))
    dataframe.columns = flattened_columns
    dataframe = dataframe.rename(
        columns={
            dataframe.columns[1]: "company_name",
            dataframe.columns[2]: "contact_email",
            dataframe.columns[3]: "contact_name",
        }
    )

    count = 0
    activity_date = _parse_date_from_label(sheet_name, _extract_year(batch.filename))
    for row in dataframe.to_dict(orient="records"):
        email = _as_text(row.get("contact_email"))
        company_name = _as_text(row.get("company_name"))
        if not email or not company_name:
            continue

        channel_breakdown = {
            "mailerlite_opens": _as_int(row.get("2026-03-26 00:00:00 | Opens")),
            "mailerlite_clicks": _as_int(row.get("mailerlite | Clicks")),
            "mailerlite_bounces": _as_int(row.get("mailerlite | Bounce")),
            "gmass_sent": _as_int(row.get("2026-03-27 00:00:00 | Sent")),
            "gmass_opens": _as_int(row.get("Gmass | Opens")),
            "gmass_responses": _as_int(row.get("Gmass | Responses")),
            "zoho_opens": _as_int(row.get("2026-03-28 00:00:00 | Opens")),
            "zoho_clicks": _as_int(row.get("Zoho | Clicks")),
            "zoho_bounces": _as_int(row.get("Zoho | Bounce")),
        }
        session.add(
            ImportedEngagementRecord(
                batch_id=batch.id,
                source_file=batch.filename,
                source_system="Reporting Workbook",
                dataset_type="jr_professionals",
                campaign_label="Junior Professionals 28 Mar",
                activity_date=activity_date,
                contact_email=email,
                contact_name=_as_text(row.get("contact_name")),
                company_name=company_name,
                total_sent=channel_breakdown["gmass_sent"],
                total_opens=
                channel_breakdown["mailerlite_opens"]
                + channel_breakdown["gmass_opens"]
                + channel_breakdown["zoho_opens"],
                total_clicks=channel_breakdown["mailerlite_clicks"] + channel_breakdown["zoho_clicks"],
                total_replies=channel_breakdown["gmass_responses"],
                total_bounces=channel_breakdown["mailerlite_bounces"] + channel_breakdown["zoho_bounces"],
                metadata_json=_serialize_json(channel_breakdown),
            )
        )
        count += 1
    return count


def _import_distributor_sheet(
    session, workbook: pd.ExcelFile, batch: UploadBatch, sheet_name: str
) -> int:
    dataframe = workbook.parse(sheet_name)
    dataframe.columns = [str(column).strip() for column in dataframe.columns]
    if all(column.startswith("Unnamed:") for column in dataframe.columns):
        promoted_headers = [_as_text(value) or f"column_{index}" for index, value in enumerate(dataframe.iloc[0])]
        dataframe = dataframe.iloc[1:].copy()
        dataframe.columns = promoted_headers
    count = 0
    activity_date = _parse_date_from_label(sheet_name, _extract_year(batch.filename))

    for row in dataframe.to_dict(orient="records"):
        email = _as_text(row.get("EMAIL") or row.get("Email"))
        store_name = _as_text(row.get("STORE NAME") or row.get("Store Name"))
        company_name = _as_text(row.get("COMPANY") or row.get("Corporate")) or store_name
        if not email or not company_name:
            continue

        sent_flag = (_as_text(row.get("Sent")) or "").lower()
        total_sent = 1 if sent_flag in {"yes", "sent", "true", "1"} else 0

        session.add(
            ImportedEngagementRecord(
                batch_id=batch.id,
                source_file=batch.filename,
                source_system="Reporting Workbook",
                dataset_type="distributor_daily",
                campaign_label=sheet_name,
                activity_date=activity_date,
                contact_email=email,
                contact_name=_as_text(row.get("Owner / Contact Person")),
                company_name=company_name,
                city=_as_text(row.get("CITY") or row.get("City")),
                state=_as_text(row.get("STATE") or row.get("State")),
                total_sent=total_sent,
                total_opens=_as_int(row.get("Opens")),
                total_replies=_as_int(row.get("Responses")),
                notes=store_name,
            )
        )
        count += 1
    return count


def _import_dutum_sheet(session, workbook: pd.ExcelFile, batch: UploadBatch) -> int:
    sheet_name = "DUTUM data - CP_open e"
    if sheet_name not in workbook.sheet_names:
        return 0

    dataframe = workbook.parse(sheet_name)
    count = 0
    for row in dataframe.to_dict(orient="records"):
        email = _as_text(row.get("email"))
        if not email:
            continue
        clicked_link = _as_text(row.get("clicked_link"))
        session.add(
            ImportedEngagementRecord(
                batch_id=batch.id,
                source_file=batch.filename,
                source_system="Reporting Workbook",
                dataset_type="dutum_open_tracking",
                campaign_label="DUTUM CP Open Events",
                activity_date=_as_datetime(row.get("email1_opened_at"))
                or _as_datetime(row.get("email1_sent_at")),
                contact_email=email,
                company_name=_as_text(row.get("company_name")),
                total_sent=1 if _as_datetime(row.get("email1_sent_at")) else 0,
                total_opens=1 if _as_datetime(row.get("email1_opened_at")) else 0,
                total_clicks=1 if clicked_link else 0,
                clicked_links_json=_serialize_json([clicked_link] if clicked_link else []),
                most_recent_open=_as_datetime(row.get("email1_opened_at")),
            )
        )
        count += 1
    return count


def _import_st_calling_sheet(session, workbook: pd.ExcelFile, batch: UploadBatch) -> int:
    sheet_name = "ST Calling - Distirbutors Respo"
    if sheet_name not in workbook.sheet_names:
        return 0

    raw = workbook.parse(sheet_name, header=None).dropna(how="all").reset_index(drop=True)
    headers = [str(value).strip() for value in raw.iloc[0].tolist()]
    dataframe = raw.iloc[1:].copy()
    dataframe.columns = headers
    count = 0

    for row in dataframe.to_dict(orient="records"):
        store_name = _as_text(row.get("Store Name"))
        if not store_name:
            continue
        remark = _as_text(row.get("Remarks"))
        outcome, next_step, scheduled_for = _classify_call_record(remark, None)
        session.add(
            ImportedCallRecord(
                batch_id=batch.id,
                source_file=batch.filename,
                source_sheet=sheet_name,
                store_name=store_name,
                phone=_as_text(row.get("Phone")),
                email=_as_text(row.get("Email")),
                address=_as_text(row.get("Address")),
                city=_as_text(row.get("City")),
                state=_as_text(row.get("State")),
                corporate=_as_text(row.get("Corporate")),
                primary_remark=remark,
                combined_remark=remark,
                outcome=outcome,
                next_step=next_step,
                scheduled_for=scheduled_for,
            )
        )
        count += 1
    return count


def _import_ap_calling_sheet(session, workbook: pd.ExcelFile, batch: UploadBatch) -> int:
    sheet_name = "AP MH Calling"
    if sheet_name not in workbook.sheet_names:
        return 0

    raw = workbook.parse(sheet_name, header=None)
    count = 0
    for _, row in raw.iloc[2:].iterrows():
        if row.dropna().empty:
            continue

        primary_remark = _as_text(row.iloc[1] if len(row) > 1 else None)
        secondary_remark = _as_text(row.iloc[2] if len(row) > 2 else None)
        store_name = _as_text(row.iloc[4] if len(row) > 4 else None)
        if not store_name:
            continue

        outcome, next_step, scheduled_for = _classify_call_record(primary_remark, secondary_remark)
        session.add(
            ImportedCallRecord(
                batch_id=batch.id,
                source_file=batch.filename,
                source_sheet=sheet_name,
                store_name=store_name,
                phone=_as_text(row.iloc[5] if len(row) > 5 else None),
                email=_as_text(row.iloc[6] if len(row) > 6 else None),
                address=_as_text(row.iloc[7] if len(row) > 7 else None),
                city=_as_text(row.iloc[9] if len(row) > 9 else None),
                state=_as_text(row.iloc[10] if len(row) > 10 else None),
                corporate=_as_text(row.iloc[11] if len(row) > 11 else None),
                primary_remark=primary_remark,
                secondary_remark=secondary_remark,
                combined_remark=" | ".join(
                    part for part in [primary_remark, secondary_remark] if part
                )
                or None,
                outcome=outcome,
                next_step=next_step,
                scheduled_for=scheduled_for,
            )
        )
        count += 1
    return count


def _ingest_reporting_workbook(batch: UploadBatch, stored_path: Path, workbook: pd.ExcelFile) -> int:
    summary: dict[str, int] = {}
    with SessionLocal() as session:
        _clear_existing_source_records(session, batch.filename)

        jr_count = _import_jr_professionals(session, workbook, batch)
        if jr_count:
            summary["jr_professionals"] = jr_count

        distributor_counts = 0
        for sheet_name in workbook.sheet_names:
            normalized_name = _normalize(sheet_name)
            if "distributor" in normalized_name and re.search(r"\d", normalized_name):
                distributor_counts += _import_distributor_sheet(session, workbook, batch, sheet_name)
        if distributor_counts:
            summary["distributor_daily"] = distributor_counts

        dutum_count = _import_dutum_sheet(session, workbook, batch)
        if dutum_count:
            summary["dutum_open_tracking"] = dutum_count

        st_call_count = _import_st_calling_sheet(session, workbook, batch)
        if st_call_count:
            summary["st_calling"] = st_call_count

        ap_call_count = _import_ap_calling_sheet(session, workbook, batch)
        if ap_call_count:
            summary["ap_calling"] = ap_call_count

        total_records = sum(summary.values())
        if total_records == 0:
            raise ValueError(
                "Workbook structure was recognized, but no importable engagement or calling rows were found."
            )

        batch_row = session.get(UploadBatch, batch.id)
        if batch_row:
            batch_row.rows_ingested = total_records
            batch_row.status = "completed"
            batch_row.document_type = "reporting_workbook"
            batch_row.processed_path = _save_summary_preview(
                batch.id,
                {
                    "source_file": batch.filename,
                    "stored_path": str(stored_path),
                    "sheet_counts": summary,
                    "sheets": workbook.sheet_names,
                },
            )
            batch_row.notes = ", ".join(f"{name}: {count}" for name, count in summary.items())
            batch_row.processed_at = datetime.utcnow()
        session.commit()
    return total_records


def process_upload(batch_id: int) -> None:
    with SessionLocal() as session:
        batch = session.get(UploadBatch, batch_id)
        if batch is None:
            return
        batch.status = "processing"
        session.commit()
        stored_path = Path(batch.stored_path)
        suffix = stored_path.suffix.lower()

    try:
        if suffix == ".csv":
            dataframe = pd.read_csv(stored_path)
            with SessionLocal() as session:
                batch = session.get(UploadBatch, batch_id)
                if batch is None:
                    return
            dataset = _detect_dataset(dataframe.columns.tolist(), suffix)
            if dataset == "gmass_opens":
                _ingest_gmass_opens(batch, dataframe)
            elif dataset == "zoho_opens":
                _ingest_zoho_opens(batch, dataframe)
            elif dataset == "zoho_clicks":
                _ingest_zoho_clicks(batch, dataframe)
            elif dataset == "campaigns":
                _ingest_campaigns(batch, dataframe)
            elif dataset == "distributors":
                _ingest_distributors(batch, dataframe)
            elif dataset == "insights":
                _ingest_insights(batch, dataframe)
            else:
                raise ValueError(
                    "Could not infer the CSV schema. Supported imports are GMass opens, Zoho opens/clicks, campaign tables, distributor tables, and insight tables."
                )
        elif suffix in {".xlsx", ".xls"}:
            workbook_type, workbook = _detect_workbook(stored_path)
            with SessionLocal() as session:
                batch = session.get(UploadBatch, batch_id)
                if batch is None:
                    return
            if workbook_type == "reporting_workbook":
                _ingest_reporting_workbook(batch, stored_path, workbook)
            else:
                dataframe = workbook.parse(workbook.sheet_names[0])
                dataset = _detect_dataset(dataframe.columns.tolist(), suffix)
                if dataset == "campaigns":
                    _ingest_campaigns(batch, dataframe)
                elif dataset == "distributors":
                    _ingest_distributors(batch, dataframe)
                elif dataset == "insights":
                    _ingest_insights(batch, dataframe)
                else:
                    raise ValueError(
                        "Unsupported workbook format. Upload the daily reporting workbook, or use a sheet with campaign, distributor, or insight columns."
                    )
        elif suffix in {".txt", ".md"}:
            with SessionLocal() as session:
                batch = session.get(UploadBatch, batch_id)
                if batch:
                    _ingest_note(batch)
            return
        else:
            raise ValueError("Unsupported file type. Use CSV, XLSX, XLS, TXT, or MD files.")
    except Exception as exc:
        with SessionLocal() as session:
            batch = session.get(UploadBatch, batch_id)
            if batch is None:
                return
            batch.status = "failed"
            batch.notes = str(exc)
            batch.processed_at = datetime.utcnow()
            session.commit()


def retry_pending_uploads() -> int:
    with SessionLocal() as session:
        pending_ids = session.scalars(
            select(UploadBatch.id).where(UploadBatch.status.in_(("stored", "processing")))
        ).all()

    for batch_id in pending_ids:
        process_upload(batch_id)

    return len(pending_ids)
