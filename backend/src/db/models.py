from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


class UploadedFile(Base):
    __tablename__ = "uploaded_files"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    original_filename: Mapped[str] = mapped_column(String(255))
    stored_filename: Mapped[str] = mapped_column(String(255))
    file_path: Mapped[str] = mapped_column(Text)
    file_type: Mapped[str] = mapped_column(String(50))
    file_size: Mapped[int] = mapped_column(Integer)
    file_hash: Mapped[str] = mapped_column(String(128), index=True)
    upload_time: Mapped[datetime] = mapped_column(default=now_utc)
    detected_source: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    detected_schema: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="uploaded")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class DatasetSource(Base):
    __tablename__ = "dataset_sources"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(255))
    source_type: Mapped[str] = mapped_column(String(255))
    official_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    automatic_download: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_login: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(50), default="not imported")
    raw_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    processed_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_downloaded: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    last_processed: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    quality_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    quality_grade: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    column_count: Mapped[int] = mapped_column(Integer, default=0)
    warnings_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class ProcessedDataset(Base):
    __tablename__ = "processed_datasets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[str] = mapped_column(String(100), index=True)
    file_path: Mapped[str] = mapped_column(Text)
    schema_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    column_count: Mapped[int] = mapped_column(Integer, default=0)
    quality_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=now_utc)


class TrainingRun(Base):
    __tablename__ = "training_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    started_at: Mapped[datetime] = mapped_column(default=now_utc)
    finished_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="running")
    datasets_used_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    model_types_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metrics_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    warnings_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    model_versions: Mapped[List["ModelVersion"]] = relationship(back_populates="training_run")


class ModelVersion(Base):
    __tablename__ = "model_versions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_name: Mapped[str] = mapped_column(String(255))
    model_type: Mapped[str] = mapped_column(String(100))
    version: Mapped[str] = mapped_column(String(100), index=True)
    file_path: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=now_utc)
    training_run_id: Mapped[Optional[int]] = mapped_column(ForeignKey("training_runs.id"), nullable=True)
    metrics_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    feature_config_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    training_run: Mapped[Optional[TrainingRun]] = relationship(back_populates="model_versions")


class AnalysisRun(Base):
    __tablename__ = "analysis_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    uploaded_file_id: Mapped[Optional[int]] = mapped_column(ForeignKey("uploaded_files.id"), nullable=True)
    model_version_id: Mapped[Optional[int]] = mapped_column(ForeignKey("model_versions.id"), nullable=True)
    satellite_type: Mapped[str] = mapped_column(String(100))
    started_at: Mapped[datetime] = mapped_column(default=now_utc)
    finished_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="running")
    overall_health_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    risk_level: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    summary_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    anomalies: Mapped[List["DetectedAnomaly"]] = relationship(back_populates="analysis_run", cascade="all, delete-orphan")


class DetectedAnomaly(Base):
    __tablename__ = "detected_anomalies"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    analysis_run_id: Mapped[int] = mapped_column(ForeignKey("analysis_runs.id"))
    timestamp: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    row_index: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    subsystem: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    fault_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    severity: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    uncertainty: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    evidence_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recommendation_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_values_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rul_estimate: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rul_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    analysis_run: Mapped[AnalysisRun] = relationship(back_populates="anomalies")


class Report(Base):
    __tablename__ = "reports"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    analysis_run_id: Mapped[int] = mapped_column(ForeignKey("analysis_runs.id"))
    report_type: Mapped[str] = mapped_column(String(20))
    file_path: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=now_utc)
    status: Mapped[str] = mapped_column(String(50), default="ready")


class SystemLog(Base):
    __tablename__ = "system_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(default=now_utc)
    level: Mapped[str] = mapped_column(String(20))
    route: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    message: Mapped[str] = mapped_column(Text)
    context_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
