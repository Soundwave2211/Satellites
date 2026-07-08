from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.src.db.database import get_db
from backend.src.db.schemas import ReportOut
from backend.src.services.report_service import generate_report, list_reports, report_file_response

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.post("/{analysis_id}/pdf", response_model=ReportOut)
def pdf(analysis_id: int, db: Session = Depends(get_db)):
    return generate_report(db, analysis_id, "pdf")


@router.post("/{analysis_id}/csv", response_model=ReportOut)
def csv(analysis_id: int, db: Session = Depends(get_db)):
    return generate_report(db, analysis_id, "csv")


@router.post("/{analysis_id}/json", response_model=ReportOut)
def json_report(analysis_id: int, db: Session = Depends(get_db)):
    return generate_report(db, analysis_id, "json")


@router.post("/{analysis_id}/html", response_model=ReportOut)
def html_report(analysis_id: int, db: Session = Depends(get_db)):
    return generate_report(db, analysis_id, "html")


@router.get("/{report_id}/download")
def download(report_id: int, db: Session = Depends(get_db)):
    return report_file_response(db, report_id)


@router.get("", response_model=list[ReportOut])
def reports(db: Session = Depends(get_db)):
    return list_reports(db)
