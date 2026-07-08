from __future__ import annotations

import shutil
from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.src.core.config import get_settings
from backend.src.db.database import get_db

router = APIRouter(prefix="/api/health", tags=["health"])


@router.get("")
def health():
    settings = get_settings()
    return {"status": "ok", "service": settings.app_name, "environment": settings.environment}


@router.get("/models")
def model_health():
    settings = get_settings()
    return {
        "ai_engine": (settings.model_dir / "ai_engine_artifacts.joblib").exists(),
        "ensemble": (settings.model_dir / "ensemble_artifacts.joblib").exists(),
        "model_dir": str(settings.model_dir),
    }


@router.get("/storage")
def storage_health():
    settings = get_settings()
    usage = shutil.disk_usage(Path("."))
    return {"data_dir": str(settings.data_dir), "report_dir": str(settings.report_dir), "free_bytes": usage.free, "total_bytes": usage.total}


@router.get("/database")
def database_health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database_url": get_settings().database_url.split("@")[-1]}
