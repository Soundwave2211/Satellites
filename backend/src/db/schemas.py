from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class UploadedFileOut(BaseModel):
    id: int
    original_filename: str
    stored_filename: str
    file_path: str
    file_type: str
    file_size: int
    file_hash: str
    upload_time: datetime
    detected_source: Optional[str] = None
    detected_schema: Optional[str] = None
    status: str
    error_message: Optional[str] = None

    model_config = {"from_attributes": True}


class TrainingRunOut(BaseModel):
    id: int
    started_at: datetime
    finished_at: Optional[datetime]
    status: str
    metrics_json: Optional[str] = None
    error_message: Optional[str] = None

    model_config = {"from_attributes": True}


class ModelVersionOut(BaseModel):
    id: int
    model_name: str
    model_type: str
    version: str
    file_path: str
    created_at: datetime
    training_run_id: Optional[int]
    is_active: bool

    model_config = {"from_attributes": True}


class AnalysisRequest(BaseModel):
    uploaded_file_id: int
    satellite_type: str = "CubeSat"
    confidence_threshold: Optional[float] = None
    risk_threshold: Optional[float] = None
    show_normal_rows: bool = False


class AnalysisRunOut(BaseModel):
    id: int
    uploaded_file_id: Optional[int]
    model_version_id: Optional[int]
    satellite_type: str
    started_at: datetime
    finished_at: Optional[datetime]
    status: str
    overall_health_score: Optional[int]
    risk_level: Optional[str]
    summary_json: Optional[str] = None
    error_message: Optional[str] = None

    model_config = {"from_attributes": True}


class ReportOut(BaseModel):
    id: int
    analysis_run_id: int
    report_type: str
    file_path: str
    created_at: datetime
    status: str

    model_config = {"from_attributes": True}


class AnalyseResponse(BaseModel):
    analysis_id: int
    overall_health_score: int
    risk_level: str
    summary: str
    detected_anomaly_count: int
    normal_row_count: int
    anomalies: list[dict[str, Any]]
    raw_result: dict[str, Any]
