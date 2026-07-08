from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend.src.db import models
from backend.src.ingestion.import_service import (
    delete_source_data,
    download_source_by_id,
    global_status,
    list_sources,
    process_all_sources,
    process_source,
    source_details,
    upload_source_file,
)


def sync_sources_to_db(db: Session) -> None:
    for source in list_sources():
        row = db.query(models.DatasetSource).filter_by(source_id=source["source_id"]).first()
        if row is None:
            row = models.DatasetSource(source_id=source["source_id"], display_name=source["display_name"], source_type=source["source_type"])
            db.add(row)
        row.display_name = source["display_name"]
        row.source_type = source["source_type"]
        row.official_url = source.get("official_url")
        row.automatic_download = bool(source.get("automatic_download"))
        row.requires_login = bool(source.get("requires_login"))
        row.status = source.get("status", "not imported")
        row.raw_path = source.get("raw_folder")
        row.processed_path = source.get("processed_folder")
        row.quality_score = source.get("quality_score")
        row.quality_grade = source.get("quality_grade")
        row.row_count = int(source.get("rows") or 0)
        row.column_count = int(source.get("columns") or 0)
        row.warnings_json = json.dumps(source.get("quality_warnings", []))
    db.commit()


__all__ = [
    "delete_source_data",
    "download_source_by_id",
    "global_status",
    "list_sources",
    "process_all_sources",
    "process_source",
    "source_details",
    "sync_sources_to_db",
    "upload_source_file",
]

