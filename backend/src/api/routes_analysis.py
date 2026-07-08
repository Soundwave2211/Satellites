from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.src.core.users import get_user_key
from backend.src.db import crud
from backend.src.db.database import get_db
from backend.src.db.schemas import AnalysisRequest
from backend.src.services.analysis_service import analyse_uploaded_file, anomaly_to_dict, get_analysis_result, list_analysis
from backend.src.services.upload_service import upload_file

router = APIRouter(prefix="/api", tags=["analysis"])


@router.post("/analyse")
def analyse(request: AnalysisRequest, user_key: str = Depends(get_user_key), db: Session = Depends(get_db)):
    return analyse_uploaded_file(db, request.uploaded_file_id, request.satellite_type, request.show_normal_rows, user_key=user_key)


@router.post("/analyse-upload")
async def analyse_upload(file: UploadFile = File(...), satellite_type: str = Form("CubeSat"), user_key: str = Depends(get_user_key), db: Session = Depends(get_db)):
    upload = await upload_file(db, file, user_key=user_key)
    return analyse_uploaded_file(db, upload.id, satellite_type, user_key=user_key)


@router.get("/analysis/runs")
def runs(db: Session = Depends(get_db)):
    return list_analysis(db)


@router.get("/analysis/runs/{analysis_id}")
def detail(analysis_id: int, db: Session = Depends(get_db)):
    result = get_analysis_result(db, analysis_id)
    if not result:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return result


@router.get("/analysis/runs/{analysis_id}/anomalies")
def anomalies(analysis_id: int, db: Session = Depends(get_db)):
    return [anomaly_to_dict(row) for row in crud.list_anomalies(db, analysis_id)]
