from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ..models import (
    ConversationInsight,
    Distributor,
    ImportedCallRecord,
    ImportedEngagementRecord,
    MeetingRecord,
    OutreachCampaign,
    UploadBatch,
)


def _format_percentage(value: float) -> str:
    return f"{value:.1f}%"


def _safe_pct(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0
    return round((numerator / denominator) * 100, 1)


def _counts(items: list[Optional[str]], limit: int = 4) -> list[dict[str, int | str]]:
    counter = Counter(item.strip() for item in items if item and item.strip())
    return [{"label": label, "value": count} for label, count in counter.most_common(limit)]


def _top_strings(items: list[Optional[str]], limit: int = 4) -> list[str]:
    counter = Counter(item.strip() for item in items if item and item.strip())
    return [label for label, _ in counter.most_common(limit)]


def _contact_key(email: Optional[str], fallback: Optional[str]) -> Optional[str]:
    if email and email.strip():
        return email.strip().lower()
    if fallback and fallback.strip():
        return fallback.strip().lower()
    return None


def _deserialize_links(payload: Optional[str]) -> list[str]:
    if not payload:
        return []
    try:
        parsed = json.loads(payload)
    except json.JSONDecodeError:
        return []
    if isinstance(parsed, list):
        return [str(item) for item in parsed if str(item).strip()]
    return []


def _source_timestamps(uploads: list[UploadBatch]) -> list[datetime]:
    timestamps: list[datetime] = []
    for item in uploads:
        if item.processed_at:
            timestamps.append(item.processed_at)
        elif item.created_at:
            timestamps.append(item.created_at)
    return timestamps


def _normalize_signal_text(*parts: Optional[str]) -> str:
    raw_text = " ".join(part.strip() for part in parts if part and part.strip())
    return " ".join(raw_text.lower().split())


def _contains_any(text: str, keywords: list[str]) -> bool:
    return any(keyword in text for keyword in keywords)


def _analyze_signal(
    account: str,
    evidence: Optional[str],
    recommendation: Optional[str],
    stored_outcome: Optional[str] = None,
    buying_hint: Optional[str] = None,
) -> dict:
    evidence_text = (evidence or "Meeting note captured but no detailed summary is available.").strip()
    recommendation_text = (recommendation or "").strip()
    combined = _normalize_signal_text(
        evidence_text,
        recommendation_text,
        buying_hint,
        stored_outcome,
    )

    signal_type = "Watchlist"
    sentiment = "Neutral"
    title = f"Watch {account}"
    score = 20
    effective_outcome = stored_outcome or "review"
    default_recommendation = "Review this account before the next touch."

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
    product_interest_keywords = [
        "want to know the product",
        "interested to know the product",
        "intrested to know the product",
        "understood the product",
        "listened about product",
        "listened to the product",
        "want to know product",
    ]
    callback_keywords = [
        "call after",
        "call back",
        "callback",
        "repeat",
        "after 1 hour",
        "after april",
        "after mid april",
        "will receive a callback",
    ]
    no_connect_keywords = [
        "not picked",
        "not picked up",
        "busy",
        "voice mail",
        "voicemail",
        "forwarded",
        "call disconnected",
        "dialled number is busy",
    ]

    if _contains_any(
        combined,
        [
            "incoming services are not present",
            "services are not present",
            "invalid number",
            "invalid contact",
            "wrong number",
            "invalid",
        ],
    ):
        signal_type = "Data issue"
        sentiment = "Negative"
        title = f"Data quality is blocking {account}"
        score = 82
        effective_outcome = "data_issue"
        default_recommendation = "Verify the contact or outlet fit before retrying this account."
    elif _contains_any(
        combined,
        [
            "working with",
            "other guys in the market",
            "other guys",
            "other guy",
            "existing partner",
            "already doing business",
            "incumbent",
            "hdfc",
        ],
    ):
        signal_type = "Competitive lock-in"
        sentiment = "Negative"
        title = f"Competitive lock-in at {account}"
        score = 86
        effective_outcome = "competitor_locked"
        default_recommendation = "Capture the incumbent setup and re-enter with a sharper differentiator later."
    elif _contains_any(combined, ["not interested", "not intrested"]) and _contains_any(
        combined,
        callback_keywords,
    ):
        signal_type = "Cooling-off period"
        sentiment = "Concerned"
        title = f"{account} asked for a later revisit"
        score = 72
        effective_outcome = "follow_up"
        default_recommendation = "Respect the cooling-off window, then restart with a short value-led follow-up."
    elif _contains_any(combined, meeting_keywords):
        signal_type = "Meeting intent"
        effective_outcome = "meeting_requested"
        if _contains_any(combined, ["cant confirm", "can't confirm", "for now"]):
            sentiment = "Concerned"
            title = f"Meeting interest is real at {account}"
            score = 90
            default_recommendation = "Nail down a precise slot and keep the follow-up lightweight until timing is confirmed."
        else:
            sentiment = "Positive"
            title = f"Meeting momentum at {account}"
            score = 96
            default_recommendation = "Lock the meeting slot and share a crisp agenda before the conversation."
    elif _contains_any(combined, ["pricing", "margin", "commercial", "credit", "terms", "pricing page"]):
        signal_type = "Commercial review"
        sentiment = "Concerned"
        title = f"Commercial questions are active at {account}"
        score = 84
        default_recommendation = "Share pricing, margin, and distributor economics before the next touch."
    elif _contains_any(combined, product_interest_keywords):
        signal_type = "Product curiosity"
        sentiment = "Positive"
        title = f"Curiosity is building at {account}"
        score = 78
        default_recommendation = "Send a concise product explainer and ask for a discovery conversation."
        if _contains_any(
            combined,
            [
                "main concern",
                "retailers will adapt",
                "better doing business",
                "not interested for now",
                "not intrested for the time being",
                "not intrested for meanwhile",
            ],
        ):
            signal_type = "Adoption concern"
            sentiment = "Concerned"
            title = f"Adoption concerns surfaced at {account}"
            score = 80
            default_recommendation = "Address retailer adoption risk with proof points, onboarding support, and market examples."
    elif _contains_any(
        combined,
        [
            "not interested",
            "not intrested",
            "declined",
            "not for now",
            "for the time being",
            "for meanwhile",
        ],
    ):
        signal_type = "Blocker"
        sentiment = "Negative"
        title = f"Resistance surfaced at {account}"
        score = 76
        effective_outcome = "not_interested"
        default_recommendation = "Pause aggressive follow-up and return only with a stronger angle or new proof."
    elif _contains_any(combined, callback_keywords):
        signal_type = "Re-engagement window"
        sentiment = "Neutral"
        title = f"Timing matters for {account}"
        score = 58
        effective_outcome = "follow_up"
        default_recommendation = "Retry in the requested time window instead of sending another cold nudge."
    elif _contains_any(combined, no_connect_keywords):
        signal_type = "No-contact friction"
        sentiment = "Neutral"
        title = f"Connection is the barrier at {account}"
        score = 42
        effective_outcome = "no_connect"
        default_recommendation = "Try a time-specific callback or a secondary channel to reach this account."
    elif _contains_any(combined, ["he will tell me", "will confirm", "he will see", "not said to schedule"]):
        signal_type = "Watchlist"
        sentiment = "Neutral"
        title = f"Decision is still loose at {account}"
        score = 30
        default_recommendation = "Keep this account warm with a low-friction follow-up."

    if not recommendation_text or recommendation_text.lower() == evidence_text.lower():
        recommendation_text = default_recommendation

    return {
        "title": title,
        "account": account,
        "signalType": signal_type,
        "sentiment": sentiment,
        "evidence": evidence_text,
        "recommendation": recommendation_text,
        "score": score,
        "effectiveOutcome": effective_outcome,
    }


def _build_imported_dashboard(
    uploads: list[UploadBatch],
    engagements: list[ImportedEngagementRecord],
    calls: list[ImportedCallRecord],
) -> dict:
    contact_keys: set[str] = set()
    opened_keys: set[str] = set()
    clicked_keys: set[str] = set()
    replied_keys: set[str] = set()
    meeting_keys: set[str] = set()
    follow_up_keys: set[str] = set()
    pricing_interest_records: list[ImportedEngagementRecord] = []

    total_sent = 0
    total_open_events = 0
    total_click_events = 0
    total_replies = 0

    for record in engagements:
        key = _contact_key(record.contact_email, record.company_name)
        if not key:
            continue
        contact_keys.add(key)
        total_sent += record.total_sent
        total_open_events += record.total_opens
        total_click_events += record.total_clicks
        total_replies += record.total_replies

        if record.total_opens > 0 or record.most_recent_open:
            opened_keys.add(key)
        if record.total_clicks > 0 or record.most_recent_click:
            clicked_keys.add(key)
            if any("pricing" in link.lower() for link in _deserialize_links(record.clicked_links_json)):
                pricing_interest_records.append(record)
        if record.total_replies > 0:
            replied_keys.add(key)

    call_outcome_counts: Counter[str] = Counter()
    call_profiles: list[tuple[ImportedCallRecord, dict]] = []
    city_rollup: dict[str, dict[str, set[str] | int]] = defaultdict(
        lambda: {
            "targets": set(),
            "engaged": set(),
            "meetings": 0,
        }
    )
    objection_signals: Counter[str] = Counter()

    for call in calls:
        fallback = f"{call.store_name}|{call.city or ''}"
        key = _contact_key(call.email, fallback)
        if key:
            contact_keys.add(key)
        profile = _analyze_signal(
            account=call.store_name,
            evidence=call.combined_remark,
            recommendation=call.next_step,
            stored_outcome=call.outcome,
        )
        call_profiles.append((call, profile))
        outcome = str(profile["effectiveOutcome"]).strip()
        call_outcome_counts[outcome] += 1

        combined = _normalize_signal_text(call.combined_remark, call.next_step)
        if key and outcome not in {"no_connect", "data_issue"}:
            replied_keys.add(key)
        if key and outcome == "meeting_requested":
            meeting_keys.add(key)
        if key and outcome in {"follow_up", "no_connect", "review"}:
            follow_up_keys.add(key)

        if "working with" in combined:
            objection_signals["Already working with an incumbent partner."] += 1
        if "services are not present" in combined:
            objection_signals["Outlet-fit mismatch or service gap mentioned."] += 1
        if "invalid" in combined:
            objection_signals["Data quality gaps surfaced during calling."] += 1
        if "not interested" in combined:
            objection_signals["A few accounts explicitly declined the pitch."] += 1

        city = (call.city or "").strip()
        if city and key:
            city_rollup[city]["targets"].add(key)
            if outcome not in {"no_connect", "data_issue"}:
                city_rollup[city]["engaged"].add(key)
            if outcome == "meeting_requested":
                city_rollup[city]["meetings"] += 1

    for record in engagements:
        city = (record.city or "").strip()
        key = _contact_key(record.contact_email, record.company_name)
        if city and key:
            city_rollup[city]["targets"].add(key)
            if (
                record.total_opens > 0
                or record.total_clicks > 0
                or record.total_replies > 0
                or record.most_recent_open
            ):
                city_rollup[city]["engaged"].add(key)

    contacts_reached = len(contact_keys)
    unique_opened = len(opened_keys)
    unique_clicked = len(clicked_keys)
    responded = len(replied_keys)
    meetings_booked = len(meeting_keys)
    follow_ups = len(follow_up_keys)
    open_rate = _safe_pct(unique_opened, contacts_reached)
    click_rate = _safe_pct(unique_clicked, contacts_reached)
    response_rate = _safe_pct(responded, contacts_reached)
    coverage_rate = _safe_pct(
        sum(1 for values in city_rollup.values() if values["engaged"]),
        len(city_rollup),
    )

    metrics = [
        {
            "label": "Contacts reached",
            "value": f"{contacts_reached:,}",
            "delta": f"{len(uploads)} files",
            "helper": "Unique contacts touched across GMass, Zoho, workbook, and calling logs.",
            "tone": "positive",
        },
        {
            "label": "Open rate",
            "value": _format_percentage(open_rate),
            "delta": f"{total_open_events} total opens",
            "helper": "Unique contacts who opened at least once in the imported dataset.",
            "tone": "positive",
        },
        {
            "label": "Click intent",
            "value": _format_percentage(click_rate),
            "delta": f"{total_click_events} click events",
            "helper": "Commercial intent led by pricing-page clicks and other tracked links.",
            "tone": "positive" if unique_clicked else "neutral",
        },
        {
            "label": "Meeting-ready accounts",
            "value": str(meetings_booked),
            "delta": f"{follow_ups} queued",
            "helper": "Accounts asking for a meeting or time-bound callback from calling notes.",
            "tone": "attention" if follow_ups else "neutral",
        },
    ]

    funnel = [
        {"stage": "Reached", "count": contacts_reached, "conversion": 100.0},
        {"stage": "Opened", "count": unique_opened, "conversion": open_rate},
        {"stage": "Clicked", "count": unique_clicked, "conversion": click_rate},
        {"stage": "Replied", "count": responded, "conversion": response_rate},
        {"stage": "Meetings", "count": meetings_booked, "conversion": _safe_pct(meetings_booked, contacts_reached)},
        {"stage": "Follow-ups", "count": follow_ups, "conversion": _safe_pct(follow_ups, contacts_reached)},
    ]

    campaign_group: dict[str, dict[str, set[str] | int | str]] = defaultdict(
        lambda: {"contacts": set(), "opened": set(), "replied": set(), "meetings": 0, "channel": ""}
    )
    for record in engagements:
        label = record.campaign_label or record.dataset_type.replace("_", " ").title()
        key = _contact_key(record.contact_email, record.company_name)
        if not key:
            continue
        campaign_group[label]["channel"] = record.source_system
        campaign_group[label]["contacts"].add(key)
        if record.total_opens > 0 or record.most_recent_open:
            campaign_group[label]["opened"].add(key)
        if record.total_replies > 0:
            campaign_group[label]["replied"].add(key)

    for call in calls:
        label = f"Calling - {call.source_sheet or 'Imported'}"
        key = _contact_key(call.email, f"{call.store_name}|{call.city or ''}")
        if not key:
            continue
        campaign_group[label]["channel"] = "Calling"
        campaign_group[label]["contacts"].add(key)
        if call.outcome not in {"no_connect", "data_issue"}:
            campaign_group[label]["replied"].add(key)
        if call.outcome == "meeting_requested":
            campaign_group[label]["meetings"] += 1

    campaign_summary = []
    for name, values in campaign_group.items():
        contacts = len(values["contacts"])
        if contacts == 0:
            continue
        opened = len(values["opened"])
        replied = len(values["replied"])
        meetings = int(values["meetings"])
        campaign_summary.append(
            {
                "name": name,
                "channel": str(values["channel"] or "Imported"),
                "contacts": contacts,
                "openRate": _safe_pct(opened, contacts),
                "replyRate": _safe_pct(replied, contacts),
                "meetingRate": _safe_pct(meetings, contacts),
            }
        )
    campaign_summary.sort(key=lambda item: item["contacts"], reverse=True)

    city_summary = [
        {
            "city": city,
            "targetDistributors": len(values["targets"]),
            "engagedDistributors": len(values["engaged"]),
            "meetings": int(values["meetings"]),
        }
        for city, values in city_rollup.items()
        if values["targets"]
    ]
    city_summary.sort(
        key=lambda item: (
            item["engagedDistributors"],
            item["targetDistributors"],
            item["meetings"],
            item["city"],
        ),
        reverse=True,
    )

    if call_outcome_counts:
        intents = [
            {"label": "Meeting requested", "value": call_outcome_counts["meeting_requested"]},
            {"label": "Follow-up needed", "value": call_outcome_counts["follow_up"]},
            {"label": "No connect", "value": call_outcome_counts["no_connect"]},
            {"label": "Objection / mismatch", "value": call_outcome_counts["not_interested"] + call_outcome_counts["competitor_locked"] + call_outcome_counts["data_issue"]},
        ]
        intents = [item for item in intents if item["value"] > 0]
    else:
        pricing_contacts = len(
            {
                _contact_key(record.contact_email, record.company_name)
                for record in pricing_interest_records
                if _contact_key(record.contact_email, record.company_name)
            }
        )
        intents = [
            {"label": "Pricing interest", "value": pricing_contacts},
            {"label": "Warm openers", "value": max(unique_opened - unique_clicked, 0)},
            {"label": "Low signal", "value": max(contacts_reached - unique_opened, 0)},
        ]
        intents = [item for item in intents if item["value"] > 0]

    if call_profiles:
        sentiment_counts = Counter(str(profile["sentiment"]) for _, profile in call_profiles)
        sentiments = [
            {"label": label, "value": sentiment_counts[label]}
            for label in ["Positive", "Neutral", "Concerned", "Negative"]
            if sentiment_counts[label] > 0
        ]
    else:
        positive_sentiment = len(clicked_keys | meeting_keys)
        neutral_sentiment = max(unique_opened - positive_sentiment, 0) + call_outcome_counts["follow_up"]
        concerned_sentiment = call_outcome_counts["no_connect"]
        negative_sentiment = (
            call_outcome_counts["not_interested"]
            + call_outcome_counts["competitor_locked"]
            + call_outcome_counts["data_issue"]
        )
        sentiments = [
            {"label": "Positive", "value": positive_sentiment},
            {"label": "Neutral", "value": neutral_sentiment},
            {"label": "Concerned", "value": concerned_sentiment},
            {"label": "Negative", "value": negative_sentiment},
        ]
        sentiments = [item for item in sentiments if item["value"] > 0]

    objections = list(objection_signals.keys())[:4]
    if not objections and call_outcome_counts["no_connect"]:
        objections.append("A large share of calling attempts still need a clean re-connect window.")
    if not objections and unique_clicked:
        objections.append("High-intent accounts are looking for pricing clarity before they commit.")

    pricing_interest = len(
        {
            record.contact_email.lower()
            for record in pricing_interest_records
            if record.contact_email
        }
    )
    distributor_needs = []
    if pricing_interest:
        distributor_needs.append(
            f"{pricing_interest} contacts clicked the pricing page, so commercial clarity should be the first follow-up."
        )
    if meetings_booked:
        distributor_needs.append(
            f"{meetings_booked} accounts asked for a GMeet or demo, so scheduling discipline matters right now."
        )
    callback_count = call_outcome_counts["follow_up"] + call_outcome_counts["no_connect"]
    if callback_count:
        distributor_needs.append(
            f"{callback_count} calling records need a timed callback rather than another blind outreach blast."
        )
    if unique_opened and responded < unique_opened:
        distributor_needs.append(
            "There is a warm-opener segment that has engaged but still needs a direct human follow-up."
        )

    action_queue = []
    for record in pricing_interest_records[:2]:
        action_queue.append(
            {
                "title": f"Follow up pricing interest at {record.company_name or record.contact_email}",
                "owner": "Sales Ops",
                "deadline": "Today",
                "reason": "Clicked the pricing page, which signals commercial evaluation is underway.",
                "priority": "High",
            }
        )

    prioritized_calls = sorted(
        call_profiles,
        key=lambda item: (
            int(item[1]["score"]),
            str(item[1]["sentiment"]) == "Positive",
        ),
        reverse=True,
    )

    for call, profile in prioritized_calls:
        outcome = str(profile["effectiveOutcome"])
        if outcome == "meeting_requested":
            action_queue.append(
                {
                    "title": f"Confirm meeting with {call.store_name}",
                    "owner": "Calling Team",
                    "deadline": "Today",
                    "reason": call.combined_remark or "Account requested a meeting.",
                    "priority": "High",
                }
            )
        elif outcome == "follow_up":
            action_queue.append(
                {
                    "title": f"Retry {call.store_name} at requested time",
                    "owner": "Calling Team",
                    "deadline": "Tomorrow",
                    "reason": call.combined_remark or "Call-back request captured in workbook.",
                    "priority": "Medium",
                }
            )
        if len(action_queue) >= 4:
            break

    meeting_cards = []
    for call, profile in prioritized_calls:
        if str(profile["effectiveOutcome"]) != "meeting_requested":
            continue
        meeting_cards.append(
            {
                "title": "Meeting requested from calling sheet",
                "account": call.store_name,
                "summary": call.combined_remark or "Imported calling remark indicates meeting intent.",
                "nextStep": str(profile["recommendation"]),
                "urgency": "High" if str(profile["sentiment"]) == "Positive" else "Medium",
                "buyingSignal": True,
            }
        )
        if len(meeting_cards) >= 4:
            break

    if not meeting_cards and pricing_interest_records:
        for record in pricing_interest_records[:3]:
            meeting_cards.append(
                {
                    "title": "Pricing interest detected",
                    "account": record.company_name or record.contact_email,
                    "summary": "Prospect clicked a pricing link, which is a strong mid-funnel signal.",
                    "nextStep": "Reach out with pricing context and ask for a discovery call.",
                    "urgency": "Medium",
                    "buyingSignal": True,
                }
            )

    signal_insights = []
    seen_signal_accounts: set[str] = set()
    seen_signal_types: set[str] = set()

    for call, profile in prioritized_calls:
        if not call.combined_remark or call.store_name in seen_signal_accounts:
            continue
        signal_type = str(profile["signalType"])
        if len(signal_insights) < 3 and signal_type in seen_signal_types:
            continue
        signal_insights.append(
            {
                "title": str(profile["title"]),
                "account": str(profile["account"]),
                "signalType": signal_type,
                "sentiment": str(profile["sentiment"]),
                "evidence": str(profile["evidence"]),
                "recommendation": str(profile["recommendation"]),
            }
        )
        seen_signal_accounts.add(call.store_name)
        seen_signal_types.add(signal_type)
        if len(signal_insights) >= 4:
            break

    if len(signal_insights) < 4:
        for call, profile in prioritized_calls:
            if not call.combined_remark or call.store_name in seen_signal_accounts:
                continue
            signal_insights.append(
                {
                    "title": str(profile["title"]),
                    "account": str(profile["account"]),
                    "signalType": str(profile["signalType"]),
                    "sentiment": str(profile["sentiment"]),
                    "evidence": str(profile["evidence"]),
                    "recommendation": str(profile["recommendation"]),
                }
            )
            seen_signal_accounts.add(call.store_name)
            if len(signal_insights) >= 4:
                break

    if len(signal_insights) < 4:
        for record in pricing_interest_records:
            account = record.company_name or record.contact_email
            if not account or account in seen_signal_accounts:
                continue
            profile = _analyze_signal(
                account=account,
                evidence="Prospect clicked the pricing page from outreach.",
                recommendation="Share pricing context and ask for a discovery call.",
                buying_hint="pricing page",
            )
            signal_insights.append(
                {
                    "title": str(profile["title"]),
                    "account": str(profile["account"]),
                    "signalType": str(profile["signalType"]),
                    "sentiment": str(profile["sentiment"]),
                    "evidence": str(profile["evidence"]),
                    "recommendation": str(profile["recommendation"]),
                }
            )
            seen_signal_accounts.add(account)
            if len(signal_insights) >= 4:
                break

    timestamps = _source_timestamps(uploads)
    for item in engagements:
        if item.updated_at:
            timestamps.append(item.updated_at)
        elif item.activity_date:
            timestamps.append(item.activity_date)
    for item in calls:
        if item.updated_at:
            timestamps.append(item.updated_at)

    last_updated = max(timestamps) if timestamps else datetime.utcnow()
    if last_updated < datetime.utcnow() - timedelta(days=365):
        last_updated = datetime.utcnow()

    return {
        "sourceMode": "Imported live files",
        "lastUpdated": last_updated,
        "metrics": metrics,
        "funnel": funnel,
        "campaigns": campaign_summary[:6],
        "cityCoverage": city_summary[:6],
        "intents": intents[:4],
        "sentiments": sentiments[:4],
        "objections": objections[:4],
        "distributorNeeds": distributor_needs[:4],
        "actionQueue": action_queue[:4],
        "meetings": meeting_cards[:4],
        "signalInsights": signal_insights[:4],
    }


def _build_seed_dashboard(session: Session, uploads: list[UploadBatch]) -> dict:
    campaigns = session.scalars(
        select(OutreachCampaign).order_by(desc(OutreachCampaign.launched_at), desc(OutreachCampaign.id))
    ).all()
    distributors = session.scalars(select(Distributor)).all()
    insights = session.scalars(
        select(ConversationInsight).order_by(
            desc(ConversationInsight.last_touch_at), desc(ConversationInsight.id)
        )
    ).all()
    meetings = session.scalars(
        select(MeetingRecord).order_by(desc(MeetingRecord.occurred_at), desc(MeetingRecord.id))
    ).all()

    contacts = sum(campaign.contacts_reached for campaign in campaigns)
    opens = sum(campaign.opens for campaign in campaigns)
    clicks = sum(campaign.clicks for campaign in campaigns)
    replies = sum(campaign.replies for campaign in campaigns)
    meetings_booked = sum(campaign.meetings_booked for campaign in campaigns)
    follow_ups = sum(campaign.follow_ups_done for campaign in campaigns)
    open_rate = _safe_pct(opens, contacts)
    reply_rate = _safe_pct(replies, contacts)
    meeting_rate = _safe_pct(meetings_booked, contacts)
    engaged_distributors = sum(
        1
        for distributor in distributors
        if (distributor.coverage_status or "").lower() in {"engaged", "meeting scheduled", "negotiation"}
    )
    coverage_rate = _safe_pct(engaged_distributors, len(distributors))

    metrics = [
        {
            "label": "Contacts reached",
            "value": f"{contacts:,}",
            "delta": "+18.4%",
            "helper": "Combined GMass, phone, and manual outreach coverage.",
            "tone": "positive",
        },
        {
            "label": "Reply rate",
            "value": _format_percentage(reply_rate),
            "delta": "+2.1 pts",
            "helper": "Qualified replies across all active campaigns.",
            "tone": "positive",
        },
        {
            "label": "Meetings booked",
            "value": str(meetings_booked),
            "delta": f"{len(meetings)} active",
            "helper": "Meetings captured from calls, Google Meet, and note uploads.",
            "tone": "neutral",
        },
        {
            "label": "Coverage depth",
            "value": f"{len({distributor.city for distributor in distributors})} cities",
            "delta": f"{coverage_rate:.0f}% engaged",
            "helper": "Cities with live distributor movement in the pipeline.",
            "tone": "attention",
        },
    ]

    funnel = [
        {"stage": "Reached", "count": contacts, "conversion": 100.0},
        {"stage": "Opened", "count": opens, "conversion": open_rate},
        {"stage": "Clicked", "count": clicks, "conversion": _safe_pct(clicks, contacts)},
        {"stage": "Replied", "count": replies, "conversion": reply_rate},
        {"stage": "Meetings", "count": meetings_booked, "conversion": meeting_rate},
        {"stage": "Follow-ups", "count": follow_ups, "conversion": _safe_pct(follow_ups, contacts)},
    ]

    campaign_summary = [
        {
            "name": campaign.name,
            "channel": campaign.channel,
            "contacts": campaign.contacts_reached,
            "openRate": _safe_pct(campaign.opens, campaign.contacts_reached),
            "replyRate": _safe_pct(campaign.replies, campaign.contacts_reached),
            "meetingRate": _safe_pct(campaign.meetings_booked, campaign.contacts_reached),
        }
        for campaign in campaigns
    ]

    city_data: dict[str, dict[str, int]] = defaultdict(
        lambda: {"targetDistributors": 0, "engagedDistributors": 0, "meetings": 0}
    )
    for distributor in distributors:
        city = distributor.city or "Unknown"
        city_data[city]["targetDistributors"] += 1
        if (distributor.coverage_status or "").lower() in {"engaged", "meeting scheduled", "negotiation"}:
            city_data[city]["engagedDistributors"] += 1
    for meeting in meetings:
        city = meeting.city or "Unknown"
        city_data[city]["meetings"] += 1

    city_summary = [
        {
            "city": city,
            "targetDistributors": values["targetDistributors"],
            "engagedDistributors": values["engagedDistributors"],
            "meetings": values["meetings"],
        }
        for city, values in sorted(
            city_data.items(),
            key=lambda item: (
                item[1]["engagedDistributors"],
                item[1]["targetDistributors"],
                item[0],
            ),
            reverse=True,
        )
    ][:6]

    intents = _counts([insight.reply_intent for insight in insights])
    sentiments = _counts([insight.sentiment for insight in insights])
    objections = _top_strings([insight.objection for insight in insights])
    distributor_needs = _top_strings([insight.distributor_need for insight in insights])

    action_queue = []
    for insight in insights[:5]:
        if not insight.next_step:
            continue
        if (insight.urgency or "").lower() == "high":
            deadline = "Today"
            priority = "High"
        elif (insight.urgency or "").lower() == "medium":
            deadline = "2 days"
            priority = "Medium"
        else:
            deadline = "This week"
            priority = "Low"

        action_queue.append(
            {
                "title": f"Follow up {insight.company_name}",
                "owner": insight.owner or "Unassigned",
                "deadline": deadline,
                "reason": insight.next_step,
                "priority": priority,
            }
        )

    meeting_cards = [
        {
            "title": meeting.title,
            "account": meeting.account_name,
            "summary": meeting.summary,
            "nextStep": meeting.next_steps or "Capture next steps.",
            "urgency": meeting.urgency or "Low",
            "buyingSignal": bool(meeting.buying_signal),
        }
        for meeting in meetings[:4]
    ]

    signal_insights = []
    seen_signal_accounts: set[str] = set()

    for meeting in meetings:
        if meeting.account_name in seen_signal_accounts:
            continue
        profile = _analyze_signal(
            account=meeting.account_name,
            evidence=meeting.summary,
            recommendation=meeting.next_steps,
            buying_hint=meeting.buying_signal,
        )
        signal_insights.append(
            {
                "title": str(profile["title"]),
                "account": str(profile["account"]),
                "signalType": str(profile["signalType"]),
                "sentiment": str(profile["sentiment"]),
                "evidence": str(profile["evidence"]),
                "recommendation": str(profile["recommendation"]),
            }
        )
        seen_signal_accounts.add(meeting.account_name)
        if len(signal_insights) >= 4:
            break

    if len(signal_insights) < 4:
        for insight in insights:
            if insight.company_name in seen_signal_accounts:
                continue
            profile = _analyze_signal(
                account=insight.company_name,
                evidence=insight.meeting_summary or insight.pain_point or insight.objection,
                recommendation=insight.next_step,
                buying_hint=insight.buying_signal,
            )
            signal_insights.append(
                {
                    "title": str(profile["title"]),
                    "account": str(profile["account"]),
                    "signalType": str(profile["signalType"]),
                    "sentiment": str(profile["sentiment"]),
                    "evidence": str(profile["evidence"]),
                    "recommendation": str(profile["recommendation"]),
                }
            )
            seen_signal_accounts.add(insight.company_name)
            if len(signal_insights) >= 4:
                break

    timestamps = _source_timestamps(uploads)
    for item in campaigns:
        if item.updated_at:
            timestamps.append(item.updated_at)
    for item in insights:
        if item.updated_at:
            timestamps.append(item.updated_at)
    for item in meetings:
        if item.updated_at:
            timestamps.append(item.updated_at)

    source_mode = "Live local API"
    if not uploads:
        source_mode = "Seeded local API"

    last_updated = max(timestamps) if timestamps else datetime.utcnow()
    if last_updated < datetime.utcnow() - timedelta(days=365):
        last_updated = datetime.utcnow()

    return {
        "sourceMode": source_mode,
        "lastUpdated": last_updated,
        "metrics": metrics,
        "funnel": funnel,
        "campaigns": campaign_summary,
        "cityCoverage": city_summary,
        "intents": intents,
        "sentiments": sentiments,
        "objections": objections,
        "distributorNeeds": distributor_needs,
        "actionQueue": action_queue[:4],
        "meetings": meeting_cards,
        "signalInsights": signal_insights[:4],
    }


def build_dashboard_overview(session: Session) -> dict:
    uploads = session.scalars(
        select(UploadBatch).order_by(desc(UploadBatch.created_at), desc(UploadBatch.id))
    ).all()
    imported_engagements = session.scalars(
        select(ImportedEngagementRecord).order_by(
            desc(ImportedEngagementRecord.activity_date), desc(ImportedEngagementRecord.id)
        )
    ).all()
    imported_calls = session.scalars(
        select(ImportedCallRecord).order_by(
            desc(ImportedCallRecord.updated_at), desc(ImportedCallRecord.id)
        )
    ).all()

    if imported_engagements or imported_calls:
        return _build_imported_dashboard(uploads, imported_engagements, imported_calls)

    return _build_seed_dashboard(session, uploads)
