from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import desc, select

from .config import settings
from .database import SessionLocal, init_database
from .models import UploadBatch
from .routers.dashboard import router as dashboard_router
from .routers.records import router as records_router
from .routers.uploads import router as uploads_router
from .services.scheduler import build_scheduler
from .services.seed import seed_demo_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    with SessionLocal() as session:
        seed_demo_data(session)

    scheduler = build_scheduler()
    scheduler.start()
    app.state.scheduler = scheduler
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(
    title="Manthan Outreach Intelligence API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard_router)
app.include_router(records_router)
app.include_router(uploads_router)


@app.get("/api/health")
def health_check() -> dict:
    with SessionLocal() as session:
        last_upload = session.scalars(
            select(UploadBatch).order_by(desc(UploadBatch.created_at), desc(UploadBatch.id)).limit(1)
        ).first()
    return {
        "status": "ok",
        "database": str(settings.database_path),
        "lastUploadStatus": last_upload.status if last_upload else "none",
    }


@app.get("/")
def root() -> dict:
    return {
        "name": "Manthan Outreach Intelligence API",
        "docs": "/docs",
        "health": "/api/health",
    }
