from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.src.core.users import get_user_key, require_admin
from backend.src.db.database import get_db
from backend.src.db.schemas import ModelVersionOut
from backend.src.services.model_registry_service import (
    activate_model,
    activate_user_model,
    active_model_versions,
    delete_model,
    delete_user_model,
    list_model_versions,
    list_user_model_versions,
)

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("", response_model=list[ModelVersionOut])
def models(db: Session = Depends(get_db)):
    return list_model_versions(db)


@router.get("/active", response_model=list[ModelVersionOut])
def active(db: Session = Depends(get_db)):
    return active_model_versions(db)


@router.get("/local/mine", response_model=list[ModelVersionOut])
def local_models(user_key: str = Depends(get_user_key), db: Session = Depends(get_db)):
    return list_user_model_versions(db, user_key)


@router.post("/local/{model_id}/activate", response_model=ModelVersionOut)
def local_activate(model_id: int, user_key: str = Depends(get_user_key), db: Session = Depends(get_db)):
    return activate_user_model(db, model_id, user_key)


@router.delete("/local/{model_id}")
def local_delete(model_id: int, user_key: str = Depends(get_user_key), db: Session = Depends(get_db)):
    if not delete_user_model(db, model_id, user_key):
        raise HTTPException(status_code=404, detail="Local model not found.")
    return {"deleted": True}


@router.post("/{model_id}/activate", response_model=ModelVersionOut)
def activate(model_id: int, _: None = Depends(require_admin), db: Session = Depends(get_db)):
    return activate_model(db, model_id)


@router.delete("/{model_id}")
def delete(model_id: int, force: bool = False, _: None = Depends(require_admin), db: Session = Depends(get_db)):
    if not delete_model(db, model_id, force=force):
        raise HTTPException(status_code=404, detail="Model not found.")
    return {"deleted": True}


@router.get("/{model_id}/metrics")
def metrics(model_id: int, db: Session = Depends(get_db)):
    row = next((item for item in list_model_versions(db) if item.id == model_id), None)
    if not row:
        raise HTTPException(status_code=404, detail="Model not found.")
    return json.loads(row.metrics_json or "{}")
