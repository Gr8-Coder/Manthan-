# Manthan Outreach Intelligence Platform

Manthan is a laptop-friendly internal operating dashboard that unifies outbound outreach metrics, meeting intelligence, and distributor master data into one source of truth. The MVP is designed to run locally with a Next.js frontend, a FastAPI backend, SQLite storage, and file-based ingestion for spreadsheets and meeting notes.

## What is included

- A Next.js analytics dashboard with KPI cards, funnel tracking, campaign performance, city coverage, and qualitative insight panels.
- A FastAPI backend with SQLite-backed domain models for campaigns, distributors, conversation insights, meeting records, and uploaded files.
- CSV/XLSX/TXT/MD upload ingestion with lightweight schema detection for campaign, distributor, and qualitative data.
- Seed data that demonstrates the full quantitative + qualitative model while keeping the app useful before live uploads exist.
- A background scheduler stub for future GMass syncs, tagging jobs, or AI summarization pipelines.

## Repo layout

```text
.
├── api
│   ├── app
│   │   ├── routers
│   │   └── services
│   └── requirements.txt
├── data
│   ├── exports
│   ├── notes
│   ├── processed
│   └── uploads
└── web
    ├── app
    ├── components
    └── lib
```

## Local run

### 1. Backend

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r api/requirements.txt
uvicorn app.main:app --app-dir api --reload
```

The backend defaults to `http://127.0.0.1:8000` and stores the SQLite database at `data/magnum.db`.

### 2. Frontend

```bash
cd web
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000` in `web/.env.local` if you want the dashboard to read from the local API. If the API is not reachable, the UI falls back to a rich demo snapshot so the layout still renders.

## Core API routes

- `GET /api/health`
- `GET /api/dashboard/overview`
- `GET /api/records/campaigns`
- `GET /api/records/distributors`
- `GET /api/records/insights`
- `GET /api/records/meetings`
- `POST /api/uploads`

## Data ingestion conventions

- Campaign files should contain columns such as `name`, `channel`, `contacts_reached`, `opens`, `clicks`, `replies`, `meetings_booked`, `follow_ups_done`.
- Qualitative outreach or reply files should contain fields such as `lead_name`, `company_name`, `reply_intent`, `lead_quality`, `sentiment`, `pain_point`, `next_step`, `urgency`.
- Distributor files should contain fields such as `name`, `city`, `state`, `tier`, `coverage_status`, `primary_contact`.
- Meeting notes can be uploaded as `.txt` or `.md` files and will be stored under `data/notes`.

## Suggested next steps

1. Replace the seed data with real uploads from GMass exports, meeting notes, and distributor spreadsheets.
2. Add LLM-driven enrichment for tagging, meeting summaries, sentiment calibration, and next-best-action generation.
3. Add a lightweight auth layer only if the tool moves beyond a single-user local workflow.
