from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from backend.src.core.config import get_settings
from backend.src.core.users import get_user_key
from backend.src.core.config_loader import load_yaml_config, satellite_profiles
from backend.src.db import crud, models
from backend.src.db.database import get_db
from backend.src.plugins.manager import list_available_plugin_files, registry
from backend.src.services.analysis_service import analyse_uploaded_file
from backend.src.services.report_service import generate_report
from backend.src.services.upload_service import upload_file
from backend.src.streaming.adapters import adapter_catalog

router = APIRouter(prefix="/api", tags=["operations"])


@router.get("/config/profiles")
def profiles():
    return satellite_profiles()


@router.get("/config/{name}")
def config_file(name: str):
    safe_name = Path(name).name
    if not safe_name.endswith(".yaml"):
        safe_name = f"{safe_name}.yaml"
    return load_yaml_config(safe_name)


@router.get("/plugins")
def plugins():
    return {"registered": registry.summary(), "available_files": list_available_plugin_files()}


@router.get("/live/adapters")
def live_adapters():
    return {"status": "interface-only", "adapters": adapter_catalog()}


@router.get("/logs")
def logs(level: Optional[str] = None, limit: int = 200):
    log_path = get_settings().data_dir.parent / "logs" / "satlog-doctor.log"
    if not log_path.exists():
        return {"entries": [], "path": str(log_path)}
    lines = log_path.read_text(encoding="utf-8", errors="ignore").splitlines()[-max(1, min(limit, 1000)) :]
    if level:
        lines = [line for line in lines if f" {level.upper()} " in line]
    return {"path": str(log_path), "entries": lines}


@router.get("/search")
def search(
    q: str = "",
    severity: Optional[str] = None,
    subsystem: Optional[str] = None,
    satellite: Optional[str] = None,
    source: Optional[str] = None,
    min_confidence: Optional[float] = None,
    db: Session = Depends(get_db),
):
    term = f"%{q.lower()}%"
    anomaly_stmt = select(models.DetectedAnomaly)
    if q:
        anomaly_stmt = anomaly_stmt.where(
            or_(
                models.DetectedAnomaly.subsystem.ilike(term),
                models.DetectedAnomaly.fault_name.ilike(term),
                models.DetectedAnomaly.severity.ilike(term),
                models.DetectedAnomaly.timestamp.ilike(term),
            )
        )
    if severity:
        anomaly_stmt = anomaly_stmt.where(models.DetectedAnomaly.severity.ilike(severity))
    if subsystem:
        anomaly_stmt = anomaly_stmt.where(models.DetectedAnomaly.subsystem.ilike(f"%{subsystem}%"))
    if min_confidence is not None:
        anomaly_stmt = anomaly_stmt.where(models.DetectedAnomaly.confidence >= min_confidence)
    anomalies = list(db.scalars(anomaly_stmt.limit(100)))

    upload_stmt = select(models.UploadedFile)
    if q:
        upload_stmt = upload_stmt.where(or_(models.UploadedFile.original_filename.ilike(term), models.UploadedFile.detected_source.ilike(term)))
    if source:
        upload_stmt = upload_stmt.where(models.UploadedFile.detected_source.ilike(f"%{source}%"))
    uploads = list(db.scalars(upload_stmt.limit(100)))

    analysis_stmt = select(models.AnalysisRun)
    if satellite:
        analysis_stmt = analysis_stmt.where(models.AnalysisRun.satellite_type.ilike(f"%{satellite}%"))
    analyses = list(db.scalars(analysis_stmt.limit(100)))

    return {
        "anomalies": [
            {
                "id": item.id,
                "analysis_run_id": item.analysis_run_id,
                "timestamp": item.timestamp,
                "subsystem": item.subsystem,
                "fault_name": item.fault_name,
                "severity": item.severity,
                "confidence": item.confidence,
            }
            for item in anomalies
        ],
        "uploads": [{"id": item.id, "filename": item.original_filename, "source": item.detected_source, "schema": item.detected_schema} for item in uploads],
        "analyses": [{"id": item.id, "satellite_type": item.satellite_type, "risk_level": item.risk_level, "status": item.status} for item in analyses],
    }


@router.post("/bulk-analysis")
async def bulk_analysis(files: list[UploadFile] = File(...), satellite_type: str = Form("CubeSat"), user_key: str = Depends(get_user_key), db: Session = Depends(get_db)):
    results = []
    for file in files:
        uploaded = await upload_file(db, file, user_key=user_key)
        analysis = analyse_uploaded_file(db, uploaded.id, satellite_type, user_key=user_key)
        results.append({"uploaded_file_id": uploaded.id, "filename": uploaded.original_filename, "analysis": analysis})
    summary = {
        "file_count": len(results),
        "anomaly_count": sum(item["analysis"]["detected_anomaly_count"] for item in results),
        "highest_risk": max((item["analysis"].get("risk_level", "unknown") for item in results), default="unknown"),
        "results": results,
    }
    if results:
        report = generate_report(db, results[0]["analysis"]["analysis_id"], "json")
        summary["summary_report_id"] = report.id
    return summary


@router.get("/notifications")
def notifications(db: Session = Depends(get_db)):
    latest_training = crud.list_training_runs(db)[:5]
    latest_reports = crud.list_reports(db)[:5]
    messages = [{"type": "training", "status": row.status, "created_at": row.started_at} for row in latest_training]
    messages.extend({"type": "report", "status": row.status, "created_at": row.created_at, "report_id": row.id} for row in latest_reports)
    return {"notifications": messages}


@router.get("/system/health")
def system_health(db: Session = Depends(get_db)):
    settings = get_settings()
    db_path = settings.database_url.replace("sqlite:///", "")
    database_size = Path(db_path).stat().st_size if settings.database_url.startswith("sqlite:///") and Path(db_path).exists() else None
    return {
        "disk": {
            "data_bytes": _directory_size(settings.data_dir),
            "reports_bytes": _directory_size(settings.report_dir),
            "models_bytes": _directory_size(settings.model_dir),
        },
        "database_size_bytes": database_size,
        "counts": {
            "uploads": len(crud.list_uploaded_files(db)),
            "analyses": len(crud.list_analysis_runs(db)),
            "training_runs": len(crud.list_training_runs(db)),
            "reports": len(crud.list_reports(db)),
            "model_versions": len(crud.list_models(db)),
        },
        "cpu_count": os.cpu_count(),
        "gpu": "available if PyTorch reports CUDA/MPS in the training runtime",
    }


def _directory_size(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(item.stat().st_size for item in path.rglob("*") if item.is_file())
