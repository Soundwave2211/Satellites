from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from backend.src.core.config import get_settings
from backend.src.core.exceptions import AnalysisError, InvalidFileError
from backend.src.core.users import user_model_dir
from backend.src.db import crud, models
from backend.src.inference import predict_upload


def _anomaly_payload(result: dict[str, Any], row: dict[str, Any], idx: int) -> dict[str, Any]:
    return {
        "timestamp": str(row.get("timestamp", "")),
        "row_index": int(row.get("row_index", idx) if str(row.get("row_index", idx)).isdigit() else idx),
        "subsystem": result.get("affected_subsystem", "Unknown subsystem"),
        "fault_name": result.get("likely_error_type", "Unknown anomaly"),
        "severity": result.get("severity", "Medium"),
        "confidence": float(result.get("confidence", 0)) / 100,
        "uncertainty": result.get("uncertainty", "high"),
        "evidence": result.get("supporting_evidence") or [result.get("evidence", "")],
        "plain_english_explanation": result.get("explanation", ""),
        "recommended_actions": result.get("recommended_corrective_actions") or result.get("recommended_checks") or [],
        "time_until_serious_failure": {
            "available": bool(result.get("time_until_serious_failure", {}).get("supported")),
            "value": None,
            "unit": None,
            "reason": result.get("time_until_serious_failure", {}).get("reason", "Insufficient degradation labels in available data"),
        },
        "raw_values": row,
    }


def _model_dir_for_user(user_key: str | None) -> Path:
    if user_key:
        local_dir = user_model_dir(user_key)
        if (local_dir / "ai_engine_artifacts.joblib").exists():
            return local_dir
    return get_settings().model_dir


def analyse_uploaded_file(db: Session, uploaded_file_id: int, satellite_type: str = "CubeSat", show_normal_rows: bool = False, user_key: str | None = None) -> dict:
    upload = crud.get_uploaded_file(db, uploaded_file_id)
    if not upload:
        raise InvalidFileError("Uploaded file not found.")
    settings = get_settings()
    run = crud.create_analysis_run(db, uploaded_file_id=upload.id, model_version_id=None, satellite_type=satellite_type, status="running")
    try:
        content = Path(upload.file_path).read_bytes()
        model_dir = _model_dir_for_user(user_key)
        result = predict_upload(content, satellite_type, model_dir, "data/raw", "data/processed", upload.original_filename)
        result["model_scope"] = "user-local" if model_dir != settings.model_dir else "global-baseline"
        result["model_owner"] = user_key if model_dir != settings.model_dir else None
        result["analysis_id"] = run.id
        anomalies = [_anomaly_payload(result, row, idx) for idx, row in enumerate(result.get("error_rows") or result.get("anomalous_rows") or [])]
        crud.finish_analysis_run(
            db,
            run.id,
            "completed",
            overall_health_score=int(result.get("overall_health_score", 0)),
            risk_level=result.get("risk_level"),
            summary_json=json.dumps(result, default=str),
        )
        for anomaly in anomalies:
            crud.create_anomaly(
                db,
                analysis_run_id=run.id,
                timestamp=anomaly["timestamp"],
                row_index=anomaly["row_index"],
                subsystem=anomaly["subsystem"],
                fault_name=anomaly["fault_name"],
                severity=anomaly["severity"],
                confidence=anomaly["confidence"],
                uncertainty=anomaly["uncertainty"],
                evidence_json=json.dumps(anomaly["evidence"], default=str),
                recommendation_json=json.dumps(anomaly["recommended_actions"], default=str),
                raw_values_json=json.dumps(anomaly["raw_values"], default=str),
                rul_estimate=anomaly["time_until_serious_failure"]["reason"],
                rul_confidence=None,
            )
        normal_count = max(0, len(result.get("timeline", [])) - len(anomalies))
        return {
            "analysis_id": run.id,
            "overall_health_score": int(result.get("overall_health_score", 0)),
            "risk_level": result.get("risk_level", "Insufficient evidence"),
            "summary": result.get("explanation", ""),
            "detected_anomaly_count": len(anomalies),
            "normal_row_count": normal_count,
            "anomalies": anomalies if not show_normal_rows else anomalies,
            "raw_result": result,
        }
    except Exception as exc:
        crud.finish_analysis_run(db, run.id, "failed", error_message=str(exc))
        raise AnalysisError(str(exc)) from exc


def list_analysis(db: Session):
    return crud.list_analysis_runs(db)


def get_analysis_result(db: Session, analysis_id: int) -> dict | None:
    run = db.get(models.AnalysisRun, analysis_id)
    if not run:
        return None
    raw = json.loads(run.summary_json or "{}")
    anomalies = [anomaly_to_dict(row) for row in crud.list_anomalies(db, analysis_id)]
    return {
        "analysis_id": run.id,
        "overall_health_score": run.overall_health_score or 0,
        "risk_level": run.risk_level or "unknown",
        "summary": raw.get("explanation", ""),
        "detected_anomaly_count": len(anomalies),
        "normal_row_count": max(0, len(raw.get("timeline", [])) - len(anomalies)),
        "anomalies": anomalies,
        "raw_result": raw,
    }


def anomaly_to_dict(row: models.DetectedAnomaly) -> dict:
    return {
        "id": row.id,
        "analysis_run_id": row.analysis_run_id,
        "timestamp": row.timestamp,
        "row_index": row.row_index,
        "subsystem": row.subsystem,
        "fault_name": row.fault_name,
        "severity": row.severity,
        "confidence": row.confidence,
        "uncertainty": row.uncertainty,
        "evidence": json.loads(row.evidence_json or "[]"),
        "recommended_actions": json.loads(row.recommendation_json or "[]"),
        "raw_values": json.loads(row.raw_values_json or "{}"),
        "time_until_serious_failure": {"available": False, "value": None, "unit": None, "reason": row.rul_estimate},
    }
