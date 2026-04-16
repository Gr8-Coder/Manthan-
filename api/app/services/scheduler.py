from apscheduler.schedulers.background import BackgroundScheduler

from .ingestion import retry_pending_uploads


def build_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone="Asia/Kolkata")
    scheduler.add_job(
        retry_pending_uploads,
        trigger="interval",
        minutes=20,
        id="retry-pending-uploads",
        replace_existing=True,
    )
    return scheduler

