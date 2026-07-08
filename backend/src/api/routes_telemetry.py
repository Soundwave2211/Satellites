from __future__ import annotations

from datetime import datetime, timezone
from io import StringIO
from typing import Any, Union

import pandas as pd
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.src.core.users import get_user_key
from backend.src.data_loader import load_upload
from backend.src.db import crud
from backend.src.db.database import get_db
from backend.src.services.analysis_service import analyse_uploaded_file
from backend.src.services.file_storage_service import store_upload_bytes
from backend.src.services.upload_ownership_service import record_upload_owner

router = APIRouter(prefix="/api/telemetry", tags=["telemetry-ingest"])


@router.post("/ingest")
def ingest_telemetry(
    payload: Union[dict[str, Any], list[dict[str, Any]]],
    satellite_type: str = Query("CubeSat"),
    analyse: bool = Query(True),
    source_name: str = Query("external-telemetry-app"),
    user_key: str = Depends(get_user_key),
    db: Session = Depends(get_db),
):
    rows = payload if isinstance(payload, list) else payload.get("rows", [payload])
    frame = pd.json_normalize(rows)
    if "timestamp" not in frame.columns:
        frame.insert(0, "timestamp", datetime.now(timezone.utc).isoformat())
    buffer = StringIO()
    frame.to_csv(buffer, index=False)
    filename = f"{source_name}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.csv"
    stored = store_upload_bytes(buffer.getvalue().encode("utf-8"), filename)
    detected_source = None
    detected_schema = None
    status = "uploaded"
    error_message = None
    try:
        _, _, detection = load_upload(buffer.getvalue().encode("utf-8"), filename)
        detected_source = detection.source.value
        detected_schema = detection.data_type.value
    except Exception as exc:
        status = "uploaded_with_warning"
        error_message = str(exc)
    upload = crud.create_uploaded_file(db, **stored, detected_source=detected_source, detected_schema=detected_schema, status=status, error_message=error_message)
    record_upload_owner(upload.id, user_key)
    result: dict[str, Any] = {"uploaded_file_id": upload.id, "rows_received": int(len(frame)), "status": upload.status}
    if analyse:
        result["analysis"] = analyse_uploaded_file(db, upload.id, satellite_type=satellite_type, user_key=user_key)
    return result
