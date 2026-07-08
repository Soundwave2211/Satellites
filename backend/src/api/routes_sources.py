from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.src.db.database import get_db
from backend.src.services.source_service import (
    delete_source_data,
    download_source_by_id,
    global_status,
    list_sources,
    process_all_sources,
    process_source,
    source_details,
    sync_sources_to_db,
    upload_source_file,
)

router = APIRouter(prefix="/api/sources", tags=["sources"])


@router.get("")
def sources(db: Session = Depends(get_db)):
    sync_sources_to_db(db)
    return list_sources()


@router.get("/status")
def status(db: Session = Depends(get_db)):
    sync_sources_to_db(db)
    return global_status()


@router.get("/{source_id}/details")
def details(source_id: str):
    try:
        return source_details(source_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/download/{source_id}")
def download(source_id: str, overwrite: bool = False, satnogs_max_pages: int = 2):
    try:
        return download_source_by_id(source_id, overwrite=overwrite, satnogs_max_pages=satnogs_max_pages)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/upload/{source_id}")
async def upload_source(source_id: str, file: UploadFile = File(...)):
    try:
        return upload_source_file(source_id, file.filename, await file.read())
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/process/{source_id}")
def process(source_id: str):
    try:
        return process_source(source_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/process-all")
def process_all():
    return process_all_sources()


@router.delete("/{source_id}")
def delete_source(source_id: str):
    try:
        return delete_source_data(source_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

