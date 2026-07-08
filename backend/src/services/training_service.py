from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Optional

from fastapi import BackgroundTasks
from sqlalchemy.orm import Session

from backend.src.core.config import get_settings
from backend.src.core.users import user_model_dir, user_training_dir
from backend.src.db import crud, models
from backend.src.db.database import SessionLocal
from backend.src.services.model_registry_service import register_training_models
from backend.src.services.upload_ownership_service import upload_ids_for_user, upload_owner
from backend.src.train import train_models


def _execute_training_run(db: Session, run: models.TrainingRun, selected: Optional[dict] = None, model_dir=None, raw_dir=None, processed_dir=None, scope: str = "global", owner: str | None = None):
    settings = get_settings()
    model_dir = model_dir or settings.model_dir
    raw_dir = raw_dir or "data/raw"
    processed_dir = processed_dir or "data/processed"
    try:
        metrics = train_models(raw_dir, model_dir, processed_dir)
        finished = crud.finish_training_run(
            db,
            run.id,
            "completed",
            datasets_used_json=json.dumps(metrics.get("datasets_used", metrics.get("training_source", ""))),
            model_types_json=json.dumps(["Transformer", "LSTM", "IsolationForest", "RandomForest", "XGBoost", "TransformerClassifier", "RUL"]),
            metrics_json=json.dumps(metrics, default=str),
            warnings_json=json.dumps([]),
        )
        register_training_models(db, finished.id, metrics, model_dir=model_dir, scope=scope, owner=owner)
        return finished
    except Exception as exc:
        return crud.finish_training_run(db, run.id, "failed", error_message=str(exc))


def start_training(db: Session, selected: Optional[dict] = None):
    run = crud.create_training_run(db)
    return _execute_training_run(db, run, selected=selected)


def start_user_training(db: Session, user_key: str, selected: Optional[dict] = None):
    run = crud.create_training_run(db)
    raw_dir, processed_dir = _prepare_user_training_files(db, user_key, selected or {})
    return _execute_training_run(
        db,
        run,
        selected=selected,
        model_dir=user_model_dir(user_key),
        raw_dir=raw_dir,
        processed_dir=processed_dir,
        scope="user",
        owner=user_key,
    )


def _run_training_background(run_id: int, selected: Optional[dict] = None) -> None:
    with SessionLocal() as db:
        run = db.get(models.TrainingRun, run_id)
        if run is None:
            return
        run.status = "running"
        db.commit()
        _execute_training_run(db, run, selected=selected)


def _run_user_training_background(run_id: int, user_key: str, selected: Optional[dict] = None) -> None:
    with SessionLocal() as db:
        run = db.get(models.TrainingRun, run_id)
        if run is None:
            return
        run.status = "running"
        db.commit()
        raw_dir, processed_dir = _prepare_user_training_files(db, user_key, selected or {})
        _execute_training_run(db, run, selected=selected, model_dir=user_model_dir(user_key), raw_dir=raw_dir, processed_dir=processed_dir, scope="user", owner=user_key)


def queue_training(db: Session, background_tasks: BackgroundTasks, selected: Optional[dict] = None):
    run = crud.create_training_run(db)
    run.status = "queued"
    db.commit()
    db.refresh(run)
    background_tasks.add_task(_run_training_background, run.id, selected)
    return run


def queue_user_training(db: Session, background_tasks: BackgroundTasks, user_key: str, selected: Optional[dict] = None):
    run = crud.create_training_run(db)
    run.status = "queued_user_local"
    db.commit()
    db.refresh(run)
    background_tasks.add_task(_run_user_training_background, run.id, user_key, selected)
    return run


def latest_training(db: Session):
    runs = crud.list_training_runs(db)
    return runs[0] if runs else None


def _prepare_user_training_files(db: Session, user_key: str, selected: dict) -> tuple[str, str]:
    base = user_training_dir(user_key)
    raw_dir = base / "raw"
    processed_dir = base / "processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    upload_ids = selected.get("uploaded_file_ids") or selected.get("upload_ids") or []
    owned_ids = upload_ids_for_user(user_key)
    if upload_ids:
        selected_ids = {int(item) for item in upload_ids}
        unauthorized = [item for item in selected_ids if upload_owner(item) not in {user_key, None}]
        if unauthorized:
            raise ValueError(f"Upload ids are not owned by this user: {unauthorized}")
        uploads = [crud.get_uploaded_file(db, item) for item in selected_ids if item in owned_ids or upload_owner(item) is None]
    else:
        uploads = [crud.get_uploaded_file(db, item) for item in owned_ids]
    copied = 0
    for upload in uploads:
        if not upload:
            continue
        source = Path(upload.file_path)
        if not source.exists():
            continue
        target = raw_dir / f"{upload.id}_{source.name}"
        shutil.copy2(source, target)
        copied += 1
    if copied == 0:
        raise ValueError("No uploaded datalogs were available for local user training.")
    return str(raw_dir), str(processed_dir)
