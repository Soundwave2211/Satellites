from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.src.core.users import get_user_key
from backend.src.db.database import get_db
from backend.src.db.schemas import UploadedFileOut
from backend.src.services import upload_service

router = APIRouter(prefix="/api", tags=["upload"])


@router.post("/upload", response_model=UploadedFileOut)
async def upload(file: UploadFile = File(...), user_key: str = Depends(get_user_key), db: Session = Depends(get_db)):
    return await upload_service.upload_file(db, file, user_key=user_key)


@router.get("/uploads", response_model=list[UploadedFileOut])
def uploads(db: Session = Depends(get_db)):
    return upload_service.list_uploads(db)


@router.get("/uploads/{file_id}", response_model=UploadedFileOut)
def upload_detail(file_id: int, db: Session = Depends(get_db)):
    row = upload_service.get_upload(db, file_id)
    if not row:
        raise HTTPException(status_code=404, detail="Upload not found.")
    return row


@router.delete("/uploads/{file_id}")
def delete_upload(file_id: int, db: Session = Depends(get_db)):
    if not upload_service.delete_upload(db, file_id):
        raise HTTPException(status_code=404, detail="Upload not found.")
    return {"deleted": True}
