from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.src.core.users import get_user_key, require_admin
from backend.src.db import crud
from backend.src.db.database import get_db
from backend.src.db.schemas import TrainingRunOut
from backend.src.services.training_service import latest_training, queue_training, queue_user_training, start_training, start_user_training
from backend.src.services.training_readiness_service import training_readiness

router = APIRouter(prefix="/api/training", tags=["training"])


@router.post("/start", response_model=TrainingRunOut)
def start(_: None = Depends(require_admin), db: Session = Depends(get_db)):
    return start_training(db)


@router.post("/start-selected", response_model=TrainingRunOut)
def start_selected(payload: Optional[dict] = None, _: None = Depends(require_admin), db: Session = Depends(get_db)):
    return start_training(db, selected=payload or {})


@router.post("/start-background", response_model=TrainingRunOut, status_code=202)
def start_background(background_tasks: BackgroundTasks, payload: Optional[dict] = None, _: None = Depends(require_admin), db: Session = Depends(get_db)):
    return queue_training(db, background_tasks, selected=payload or {})


@router.post("/local/start", response_model=TrainingRunOut)
def local_start(payload: Optional[dict] = None, user_key: str = Depends(get_user_key), db: Session = Depends(get_db)):
    return start_user_training(db, user_key=user_key, selected=payload or {})


@router.post("/local/start-background", response_model=TrainingRunOut, status_code=202)
def local_start_background(background_tasks: BackgroundTasks, payload: Optional[dict] = None, user_key: str = Depends(get_user_key), db: Session = Depends(get_db)):
    return queue_user_training(db, background_tasks, user_key=user_key, selected=payload or {})


@router.get("/readiness")
def readiness():
    return training_readiness()


@router.get("/runs", response_model=list[TrainingRunOut])
def runs(db: Session = Depends(get_db)):
    return crud.list_training_runs(db)


@router.get("/runs/{run_id}", response_model=TrainingRunOut)
def run_detail(run_id: int, db: Session = Depends(get_db)):
    row = db.get(__import__("backend.src.db.models", fromlist=["TrainingRun"]).TrainingRun, run_id)
    if not row:
        raise HTTPException(status_code=404, detail="Training run not found.")
    return row


@router.get("/latest", response_model=Optional[TrainingRunOut])
def latest(db: Session = Depends(get_db)):
    return latest_training(db)
