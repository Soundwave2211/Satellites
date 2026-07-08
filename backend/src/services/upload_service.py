from __future__ import annotations

from sqlalchemy.orm import Session

from backend.src.data_loader import load_upload
from backend.src.db import crud
from backend.src.services.file_storage_service import delete_file_safely, store_upload_file
from backend.src.services.upload_ownership_service import record_upload_owner


async def upload_file(db: Session, file, user_key: str = "local-user") -> object:
    stored = await store_upload_file(file)
    detected_source = None
    detected_schema = None
    try:
        content = open(stored["file_path"], "rb").read()
        _, _, detection = load_upload(content, stored["original_filename"])
        detected_source = detection.source.value
        detected_schema = detection.data_type.value
        status = "uploaded"
        error_message = None
    except Exception as exc:
        status = "uploaded_with_warning"
        error_message = str(exc)
    row = crud.create_uploaded_file(db, **stored, detected_source=detected_source, detected_schema=detected_schema, status=status, error_message=error_message)
    record_upload_owner(row.id, user_key)
    return row


def list_uploads(db: Session) -> list:
    return crud.list_uploaded_files(db)


def get_upload(db: Session, file_id: int):
    return crud.get_uploaded_file(db, file_id)


def delete_upload(db: Session, file_id: int) -> bool:
    row = crud.get_uploaded_file(db, file_id)
    if not row:
        return False
    delete_file_safely(row.file_path)
    return crud.delete_uploaded_file(db, file_id)
