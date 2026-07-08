from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models


def create_uploaded_file(db: Session, **values) -> models.UploadedFile:
    row = models.UploadedFile(**values)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_uploaded_files(db: Session) -> list[models.UploadedFile]:
    return list(db.scalars(select(models.UploadedFile).order_by(models.UploadedFile.upload_time.desc())))


def get_uploaded_file(db: Session, file_id: int) -> models.UploadedFile | None:
    return db.get(models.UploadedFile, file_id)


def delete_uploaded_file(db: Session, file_id: int) -> bool:
    row = db.get(models.UploadedFile, file_id)
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True


def create_training_run(db: Session) -> models.TrainingRun:
    row = models.TrainingRun(status="running")
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def finish_training_run(db: Session, run_id: int, status: str, **values) -> models.TrainingRun:
    row = db.get(models.TrainingRun, run_id)
    if row is None:
        raise KeyError(run_id)
    row.status = status
    row.finished_at = datetime.now(timezone.utc)
    for key, value in values.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def list_training_runs(db: Session) -> list[models.TrainingRun]:
    return list(db.scalars(select(models.TrainingRun).order_by(models.TrainingRun.started_at.desc())))


def create_model_version(db: Session, **values) -> models.ModelVersion:
    row = models.ModelVersion(**values)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_models(db: Session) -> list[models.ModelVersion]:
    return list(db.scalars(select(models.ModelVersion).order_by(models.ModelVersion.created_at.desc())))


def active_models(db: Session) -> list[models.ModelVersion]:
    return list(db.scalars(select(models.ModelVersion).where(models.ModelVersion.is_active.is_(True))))


def set_active_model(db: Session, model_id: int) -> models.ModelVersion | None:
    target = db.get(models.ModelVersion, model_id)
    if not target:
        return None
    for row in db.scalars(select(models.ModelVersion).where(models.ModelVersion.model_type == target.model_type)):
        row.is_active = False
    target.is_active = True
    db.commit()
    db.refresh(target)
    return target


def create_analysis_run(db: Session, **values) -> models.AnalysisRun:
    row = models.AnalysisRun(**values)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def finish_analysis_run(db: Session, analysis_id: int, status: str, **values) -> models.AnalysisRun:
    row = db.get(models.AnalysisRun, analysis_id)
    if row is None:
        raise KeyError(analysis_id)
    row.status = status
    row.finished_at = datetime.now(timezone.utc)
    for key, value in values.items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


def create_anomaly(db: Session, **values) -> models.DetectedAnomaly:
    row = models.DetectedAnomaly(**values)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_analysis_runs(db: Session) -> list[models.AnalysisRun]:
    return list(db.scalars(select(models.AnalysisRun).order_by(models.AnalysisRun.started_at.desc())))


def list_anomalies(db: Session, analysis_id: int) -> list[models.DetectedAnomaly]:
    return list(db.scalars(select(models.DetectedAnomaly).where(models.DetectedAnomaly.analysis_run_id == analysis_id)))


def create_report(db: Session, **values) -> models.Report:
    row = models.Report(**values)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def list_reports(db: Session) -> list[models.Report]:
    return list(db.scalars(select(models.Report).order_by(models.Report.created_at.desc())))
