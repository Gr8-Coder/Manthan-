import shutil
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_session
from ..models import UploadBatch
from ..schemas import UploadBatchRead
from ..services.ingestion import process_upload

router = APIRouter(prefix="/api/uploads", tags=["uploads"])

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".txt", ".md"}


def _store_uploaded_file(file: UploadFile) -> Path:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Use CSV, XLSX, XLS, TXT, or MD files.",
        )

    timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    unique_name = f"{timestamp}-{uuid4().hex}{suffix}"
    destination = settings.upload_dir / unique_name

    with destination.open("wb") as output_stream:
        shutil.copyfileobj(file.file, output_stream)

    return destination


@router.get("", response_model=list[UploadBatchRead])
def list_uploads(
    limit: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_session),
) -> list[UploadBatch]:
    return session.scalars(
        select(UploadBatch).order_by(desc(UploadBatch.created_at), desc(UploadBatch.id)).limit(limit)
    ).all()


@router.post("", response_model=UploadBatchRead, status_code=202)
def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    source: str = Form(default="manual_upload"),
    session: Session = Depends(get_session),
) -> UploadBatch:
    stored_path = _store_uploaded_file(file)
    batch = UploadBatch(
        filename=file.filename or stored_path.name,
        source=source,
        status="stored",
        stored_path=str(stored_path),
    )
    session.add(batch)
    session.commit()
    session.refresh(batch)

    background_tasks.add_task(process_upload, batch.id)
    return batch

