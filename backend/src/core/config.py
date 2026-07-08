from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "SatLog Doctor"
    environment: str = "development"
    database_url: str = "sqlite:///./backend/satlog_doctor.sqlite3"
    data_dir: Path = Path("backend/data")
    model_dir: Path = Path("backend/saved_models")
    report_dir: Path = Path("backend/reports")
    max_upload_size_mb: int = 250
    allowed_extensions: str = ".csv,.xlsx,.xls,.json,.txt,.log,.zip,.parquet"
    satnogs_max_pages: int = 2
    enable_kaggle_download: bool = False
    log_level: str = "INFO"
    admin_api_token: str = ""
    local_model_root: Path = Path("backend/saved_models/users")

    model_config = SettingsConfigDict(env_file="backend/.env", env_file_encoding="utf-8", extra="ignore")

    @property
    def allowed_extension_set(self) -> set[str]:
        return {item.strip().lower() for item in self.allowed_extensions.split(",") if item.strip()}


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.model_dir.mkdir(parents=True, exist_ok=True)
    settings.report_dir.mkdir(parents=True, exist_ok=True)
    return settings
