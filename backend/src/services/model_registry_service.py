from __future__ import annotations

import json
from pathlib import Path

import joblib
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.src.core.exceptions import ModelNotFoundError
from backend.src.db import crud, models


MODEL_FILES = {
    "AI Engine Ensemble": ("ensemble", "backend/saved_models/ai_engine_artifacts.joblib"),
    "Legacy Ensemble Alias": ("ensemble", "backend/saved_models/ensemble_artifacts.joblib"),
}


def _model_scope(row: models.ModelVersion) -> dict:
    try:
        return json.loads(row.feature_config_json or "{}")
    except Exception:
        return {}


def register_training_models(db: Session, training_run_id: int | None, metrics: dict, model_dir: Path | str = "backend/saved_models", scope: str = "global", owner: str | None = None) -> None:
    version = str(metrics.get("version") or metrics.get("metadata", {}).get("version") or "unknown")
    model_dir = Path(model_dir)
    files = {
        "AI Engine Ensemble": ("ensemble", model_dir / "ai_engine_artifacts.joblib"),
        "Legacy Ensemble Alias": ("ensemble", model_dir / "ensemble_artifacts.joblib"),
    }
    for name, (model_type, path) in files.items():
        if Path(path).exists():
            crud.create_model_version(
                db,
                model_name=name if scope == "global" else f"{name} ({owner or 'local user'})",
                model_type=model_type,
                version=version,
                file_path=str(path),
                training_run_id=training_run_id,
                metrics_json=json.dumps(metrics.get("metrics", metrics), default=str),
                feature_config_json=json.dumps({"features": metrics.get("features", []), "scope": scope, "owner": owner, "protected": scope == "global"}, default=str),
                is_active=name == "AI Engine Ensemble" and scope == "global",
            )


def discover_saved_models(db: Session) -> None:
    existing_paths = {row.file_path for row in crud.list_models(db)}
    metrics: dict = {}
    metrics_path = Path("backend/saved_models/training_metrics.joblib")
    if metrics_path.exists():
        try:
            metrics = joblib.load(metrics_path)
        except Exception:
            metrics = {}
    for name, (model_type, path) in MODEL_FILES.items():
        model_path = Path(path)
        if not model_path.exists() or path in existing_paths:
            continue
        has_active_type = db.scalar(select(models.ModelVersion).where(models.ModelVersion.model_type == model_type, models.ModelVersion.is_active.is_(True))) is not None
        crud.create_model_version(
            db,
            model_name=name,
            model_type=model_type,
            version=str(metrics.get("version") or metrics.get("metadata", {}).get("version") or "discovered"),
            file_path=path,
            training_run_id=None,
            metrics_json=json.dumps(metrics, default=str),
            feature_config_json=json.dumps({"source": "discovered saved artifact"}, default=str),
            is_active=(not has_active_type and name == "AI Engine Ensemble"),
        )


def list_model_versions(db: Session):
    discover_saved_models(db)
    return crud.list_models(db)


def list_user_model_versions(db: Session, user_key: str):
    discover_saved_models(db)
    return [row for row in crud.list_models(db) if _model_scope(row).get("scope") == "user" and _model_scope(row).get("owner") == user_key]


def active_model_versions(db: Session):
    discover_saved_models(db)
    return crud.active_models(db)


def activate_model(db: Session, model_id: int):
    row = crud.set_active_model(db, model_id)
    if row is None:
        raise ModelNotFoundError("Model version not found.")
    return row


def activate_user_model(db: Session, model_id: int, user_key: str):
    row = db.get(models.ModelVersion, model_id)
    if row is None:
        raise ModelNotFoundError("Model version not found.")
    scope = _model_scope(row)
    if scope.get("scope") != "user" or scope.get("owner") != user_key:
        raise ModelNotFoundError("Users can only activate their own local model versions.")
    for item in crud.list_models(db):
        item_scope = _model_scope(item)
        if item_scope.get("scope") == "user" and item_scope.get("owner") == user_key:
            item.is_active = False
    row.is_active = True
    db.commit()
    db.refresh(row)
    return row


def delete_model(db: Session, model_id: int, force: bool = False) -> bool:
    row = db.get(__import__("backend.src.db.models", fromlist=["ModelVersion"]).ModelVersion, model_id)
    if row is None:
        return False
    if row.is_active and not force:
        raise ModelNotFoundError("Refusing to delete active model without force=true.")
    db.delete(row)
    db.commit()
    return True


def delete_user_model(db: Session, model_id: int, user_key: str) -> bool:
    row = db.get(models.ModelVersion, model_id)
    if row is None:
        return False
    scope = _model_scope(row)
    if scope.get("scope") != "user" or scope.get("owner") != user_key:
        raise ModelNotFoundError("Users can only delete their own local model versions.")
    if row.is_active:
        raise ModelNotFoundError("Refusing to delete the active local model. Activate another local model first.")
    db.delete(row)
    db.commit()
    return True
