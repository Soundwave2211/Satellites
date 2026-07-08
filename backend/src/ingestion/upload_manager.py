from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path

from .source_registry import SourceDefinition


MAX_UPLOAD_BYTES = 250 * 1024 * 1024
SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".json", ".parquet", ".txt", ".log", ".zip", ".npy", ".mat"}


@dataclass
class StoredUpload:
    filename: str
    stored_path: str
    sha256: str
    size_bytes: int
    extracted_files: list[str]


def _safe_filename(filename: str) -> str:
    name = Path(filename).name
    return "".join(ch if ch.isalnum() or ch in {".", "_", "-"} else "_" for ch in name)[:180]


def _safe_extract_zip(zip_path: Path, destination: Path) -> list[str]:
    extracted: list[str] = []
    with zipfile.ZipFile(zip_path) as zf:
        for member in zf.infolist():
            if member.is_dir() or "__macosx" in member.filename.lower():
                continue
            member_path = Path(member.filename)
            if member_path.is_absolute() or ".." in member_path.parts:
                continue
            target = destination / Path(member.filename).name
            if not str(target.resolve()).startswith(str(destination.resolve())):
                raise ValueError(f"Unsafe ZIP path rejected: {member.filename}")
            if target.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue
            with zf.open(member) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            extracted.append(str(target))
    return extracted


def store_upload(source: SourceDefinition, filename: str, content: bytes) -> StoredUpload:
    if len(content) > MAX_UPLOAD_BYTES:
        raise ValueError("Upload is too large for the local import centre limit.")
    safe_name = _safe_filename(filename)
    suffix = Path(safe_name).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file extension: {suffix}")
    raw_folder = Path(source.raw_folder)
    raw_folder.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(content).hexdigest()
    stored_path = raw_folder / f"{digest[:12]}_{safe_name}"
    stored_path.write_bytes(content)
    extracted_files: list[str] = []
    if suffix == ".zip":
        extract_dir = raw_folder / f"{stored_path.stem}_extracted"
        extract_dir.mkdir(parents=True, exist_ok=True)
        extracted_files = _safe_extract_zip(stored_path, extract_dir)
    metadata = StoredUpload(
        filename=safe_name,
        stored_path=str(stored_path),
        sha256=digest,
        size_bytes=len(content),
        extracted_files=extracted_files,
    )
    (raw_folder / f"{stored_path.stem}.metadata.json").write_text(json.dumps(asdict(metadata), indent=2), encoding="utf-8")
    return metadata
