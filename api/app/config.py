import os
from pathlib import Path


class Settings:
    def __init__(self) -> None:
        self.base_dir = Path(__file__).resolve().parents[2]
        self.data_dir = self.base_dir / "data"
        self.database_path = self.data_dir / "magnum.db"
        self.upload_dir = self.data_dir / "uploads"
        self.processed_dir = self.data_dir / "processed"
        self.export_dir = self.data_dir / "exports"
        self.notes_dir = self.data_dir / "notes"
        self.gmass_api_key = os.getenv("GMASS_API_KEY")
        self.gmass_base_url = os.getenv("GMASS_BASE_URL", "https://api.gmass.co/api")
        self.allowed_origins = [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]

    def ensure_directories(self) -> None:
        for path in (
            self.data_dir,
            self.upload_dir,
            self.processed_dir,
            self.export_dir,
            self.notes_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)


settings = Settings()
