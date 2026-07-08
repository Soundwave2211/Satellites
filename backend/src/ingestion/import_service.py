from __future__ import annotations

import io
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from ..file_detection import build_detection, detect_file_kind
from .download_manager import download_source
from .schema_mapper import map_dataframe_to_internal
from .source_registry import QUALITY_ROOT, SOURCES, SourceDefinition, ensure_ingestion_directories, get_source
from .upload_manager import store_upload


READABLE_EXTENSIONS = {".csv", ".xlsx", ".xls", ".json", ".parquet", ".txt", ".log"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _source_quality_path(source_id: str) -> Path:
    return QUALITY_ROOT / f"{source_id}.json"


def _read_dataframe(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path, nrows=50000)
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path, nrows=50000)
    if suffix == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict) and "results" in payload:
            payload = payload["results"]
        return pd.json_normalize(payload).head(50000)
    if suffix == ".parquet":
        return pd.read_parquet(path).head(50000)
    if suffix in {".txt", ".log"}:
        rows = [{"row_id": i, "message": line.strip()} for i, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines()) if line.strip()]
        return pd.DataFrame(rows[:50000])
    raise ValueError(f"Unsupported readable file type: {path.suffix}")


def _read_head(path: Path, size: int = 4096) -> bytes:
    with path.open("rb") as handle:
        return handle.read(size)


def _raw_files(source: SourceDefinition) -> list[Path]:
    raw_folder = Path(source.raw_folder)
    if not raw_folder.exists():
        return []
    return [
        p
        for p in raw_folder.rglob("*")
        if p.is_file()
        and p.suffix.lower() in READABLE_EXTENSIONS
        and not p.name.endswith(".metadata.json")
        and "download_result" not in p.name
    ]


def _processed_files(source: SourceDefinition) -> list[Path]:
    folder = Path(source.processed_folder)
    return sorted(folder.glob(f"{source.source_id}_*.parquet")) + sorted(folder.glob(f"{source.source_id}_*.csv"))


def _latest_mtime(paths: list[Path]) -> str | None:
    if not paths:
        return None
    return datetime.fromtimestamp(max(p.stat().st_mtime for p in paths), tz=timezone.utc).isoformat()


def source_status(source: SourceDefinition) -> dict[str, Any]:
    raw = _raw_files(source)
    processed = _processed_files(source)
    quality_path = _source_quality_path(source.source_id)
    quality: dict[str, Any] = {}
    if quality_path.exists():
        try:
            quality = json.loads(quality_path.read_text(encoding="utf-8"))
        except Exception:
            quality = {}
    rows = int(quality.get("total_rows", 0))
    columns = int(quality.get("max_columns", 0))
    status = "not imported"
    if raw:
        status = "raw available"
    if processed:
        status = "processed"
    if quality.get("errors"):
        status = "processed with warnings"
    return {
        **source.to_dict(),
        "status": status,
        "last_downloaded": _latest_mtime(raw),
        "last_processed": _latest_mtime(processed),
        "raw_file_count": len(raw),
        "processed_file_count": len(processed),
        "rows": rows,
        "columns": columns,
        "quality_score": quality.get("quality_score"),
        "quality_grade": quality.get("quality_grade"),
        "quality_warnings": quality.get("quality_warnings", []),
    }


def list_sources() -> list[dict[str, Any]]:
    ensure_ingestion_directories()
    return [source_status(source) for source in SOURCES.values()]


def global_status() -> dict[str, Any]:
    sources = list_sources()
    return {
        "source_count": len(sources),
        "processed_count": sum(1 for source in sources if source["processed_file_count"] > 0),
        "raw_available_count": sum(1 for source in sources if source["raw_file_count"] > 0),
        "total_rows": sum(int(source.get("rows") or 0) for source in sources),
        "average_quality_score": round(
            sum(float(source.get("quality_score") or 0) for source in sources) / max(len(sources), 1),
            2,
        ),
        "sources": sources,
    }


def download_source_by_id(source_id: str, overwrite: bool = False, satnogs_max_pages: int = 2) -> dict[str, Any]:
    ensure_ingestion_directories()
    source = get_source(source_id)
    result = download_source(source, overwrite=overwrite, satnogs_max_pages=satnogs_max_pages)
    return asdict(result)


def upload_source_file(source_id: str, filename: str, content: bytes) -> dict[str, Any]:
    ensure_ingestion_directories()
    source = get_source(source_id)
    result = store_upload(source, filename, content)
    return asdict(result)


def process_source(source_id: str) -> dict[str, Any]:
    ensure_ingestion_directories()
    source = get_source(source_id)
    raw_files = _raw_files(source)
    if not raw_files:
        summary = {
            "source_id": source_id,
            "processed": False,
            "message": "No raw files are available. Download or upload files first.",
            "errors": [],
        }
        _source_quality_path(source_id).write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return summary

    processed_folder = Path(source.processed_folder)
    processed_folder.mkdir(parents=True, exist_ok=True)
    processed_files: list[str] = []
    reports: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []

    for idx, raw_file in enumerate(raw_files, start=1):
        try:
            df = _read_dataframe(raw_file)
            detection = build_detection(str(raw_file), detect_file_kind(raw_file.name, _read_head(raw_file)), df.columns)
            cleaned, metadata = map_dataframe_to_internal(df, detection.data_type, source.display_name, str(raw_file))
            base = f"{source.source_id}_{idx:02d}_{raw_file.stem[:40]}"
            csv_path = processed_folder / f"{base}.csv"
            parquet_path = processed_folder / f"{base}.parquet"
            meta_path = processed_folder / f"{base}.metadata.json"
            cleaned.to_csv(csv_path, index=False)
            try:
                cleaned.to_parquet(parquet_path, index=False)
                processed_files.append(str(parquet_path))
            except Exception as exc:
                metadata.setdefault("warnings", []).append(f"Parquet write failed; CSV was saved: {exc}")
            metadata["file_detection"] = {
                "kind": detection.kind.value,
                "source": detection.source.value,
                "data_type": detection.data_type.value,
                "confidence": detection.confidence,
                "notes": detection.notes,
            }
            metadata["processed_csv"] = str(csv_path)
            metadata["processed_parquet"] = str(parquet_path) if parquet_path.exists() else None
            meta_path.write_text(json.dumps(metadata, indent=2, default=str), encoding="utf-8")
            processed_files.append(str(csv_path))
            reports.append(metadata)
        except Exception as exc:
            errors.append(
                {
                    "file": str(raw_file),
                    "reason": str(exc),
                    "fix": "Check that the file is readable and uses CSV, Excel, JSON, Parquet, TXT/log, or a supported ZIP export.",
                }
            )

    total_rows = sum(int(report.get("quality_report", {}).get("row_count", 0)) for report in reports)
    max_columns = max([int(report.get("quality_report", {}).get("column_count", 0)) for report in reports] or [0])
    quality_scores = [int(report.get("quality_report", {}).get("quality_score", 0)) for report in reports]
    warnings = [warning for report in reports for warning in report.get("quality_report", {}).get("quality_warnings", [])]
    summary = {
        "source_id": source_id,
        "processed": bool(reports),
        "processed_at": _now(),
        "processed_files": processed_files,
        "metadata_files": [str(p) for p in processed_folder.glob(f"{source.source_id}_*.metadata.json")],
        "total_rows": total_rows,
        "max_columns": max_columns,
        "quality_score": round(sum(quality_scores) / len(quality_scores), 2) if quality_scores else 0,
        "quality_grade": reports[0].get("quality_report", {}).get("quality_grade", "unusable") if reports else "unusable",
        "quality_warnings": sorted(set(warnings)),
        "reports": reports,
        "errors": errors,
    }
    _source_quality_path(source_id).write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    return summary


def process_all_sources() -> dict[str, Any]:
    results = {}
    for source_id in SOURCES:
        results[source_id] = process_source(source_id)
    return {"processed_at": _now(), "results": results}


def source_details(source_id: str) -> dict[str, Any]:
    source = get_source(source_id)
    raw = [str(p) for p in _raw_files(source)]
    processed = [str(p) for p in _processed_files(source)]
    quality_path = _source_quality_path(source_id)
    quality = json.loads(quality_path.read_text(encoding="utf-8")) if quality_path.exists() else {}
    return {
        "source": source_status(source),
        "raw_files": raw,
        "processed_files": processed,
        "quality_report": quality,
    }


def delete_source_data(source_id: str) -> dict[str, Any]:
    source = get_source(source_id)
    deleted: list[str] = []
    for folder in [Path(source.raw_folder), Path(source.processed_folder)]:
        if not folder.exists():
            continue
        for path in folder.rglob("*"):
            if path.is_file():
                path.unlink()
                deleted.append(str(path))
    quality_path = _source_quality_path(source_id)
    if quality_path.exists():
        quality_path.unlink()
        deleted.append(str(quality_path))
    return {"source_id": source_id, "deleted_files": deleted}
