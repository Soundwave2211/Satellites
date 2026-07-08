from __future__ import annotations

import logging

from fastapi import Depends, FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from backend.src.api.routes_analysis import router as analysis_router
from backend.src.api.routes_health import router as health_router
from backend.src.api.routes_models import router as models_router
from backend.src.api.routes_operations import router as operations_router
from backend.src.api.routes_reports import router as reports_router
from backend.src.api.routes_sources import router as sources_router
from backend.src.api.routes_training import router as training_router
from backend.src.api.routes_telemetry import router as telemetry_router
from backend.src.api.routes_upload import router as upload_router
from backend.src.core.config import get_settings
from backend.src.core.exceptions import SatLogError, satlog_exception_handler
from backend.src.core.logging_config import configure_logging, request_logging_middleware
from backend.src.core.rate_limit import rate_limit_middleware
from backend.src.core.users import get_user_key, require_admin
from backend.src.db.database import get_db, init_db
from backend.src.report_generator import generate_csv_report, generate_json_report, generate_pdf_text_report
from backend.src.services.analysis_service import analyse_uploaded_file
from backend.src.services.training_service import start_training
from backend.src.services.upload_service import upload_file


settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("satlog_doctor")

app = FastAPI(title=settings.app_name, version="1.0.0")
app.add_exception_handler(SatLogError, satlog_exception_handler)
app.middleware("http")(request_logging_middleware)
app.middleware("http")(rate_limit_middleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()
for router in [health_router, upload_router, sources_router, training_router, models_router, analysis_router, reports_router, operations_router, telemetry_router]:
    app.include_router(router)


@app.get("/health")
def legacy_health() -> dict:
    return {"status": "ok", "service": "satlog-doctor", "models_saved": (settings.model_dir / "ensemble_artifacts.joblib").exists()}


@app.post("/train")
def legacy_train(_: None = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    run = start_training(db)
    if run.status == "failed":
        raise HTTPException(status_code=400, detail=run.error_message)
    return {"training_run_id": run.id, "status": run.status, "metrics_json": run.metrics_json}


@app.post("/predict")
async def legacy_predict(file: UploadFile = File(...), satellite_type: str = Form("CubeSat"), user_key: str = Depends(get_user_key), db: Session = Depends(get_db)) -> dict:
    uploaded = await upload_file(db, file, user_key=user_key)
    return analyse_uploaded_file(db, uploaded.id, satellite_type, user_key=user_key)["raw_result"]


@app.post("/reports/{report_format}")
async def legacy_report(report_format: str, file: UploadFile = File(...), satellite_type: str = Form("CubeSat"), user_key: str = Depends(get_user_key), db: Session = Depends(get_db)) -> Response:
    uploaded = await upload_file(db, file, user_key=user_key)
    result = analyse_uploaded_file(db, uploaded.id, satellite_type, user_key=user_key)["raw_result"]
    if report_format == "json":
        return Response(content=generate_json_report(result), media_type="application/json", headers={"Content-Disposition": "attachment; filename=satlog-doctor-report.json"})
    if report_format == "csv":
        return Response(content=generate_csv_report(result), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=satlog-doctor-error-rows.csv"})
    if report_format == "pdf":
        return Response(content=generate_pdf_text_report(result), media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=satlog-doctor-report.pdf"})
    raise HTTPException(status_code=400, detail="report_format must be json, csv, or pdf.")
