from __future__ import annotations

import hashlib
import uuid
import zipfile
from io import BytesIO
from pathlib import Path

from fastapi import UploadFile

from backend.src.core.config import get_settings
from backend.src.core.exceptions import InvalidFileError


def safe_upload_dir() -> Path:
    path = get_settings().data_dir / "uploads"
    path.mkdir(parents=True, exist_ok=True)
    return path


async def store_upload_file(file: UploadFile) -> dict:
    settings = get_settings()
    suffix = Path(file.filename or "upload").suffix.lower()
    if suffix not in settings.allowed_extension_set:
        raise InvalidFileError(f"Unsupported file type: {suffix}")
    content = await file.read()
    if len(content) > settings.max_upload_size_mb * 1024 * 1024:
        raise InvalidFileError("File exceeds configured upload size limit.")
    if suffix == ".zip":
        _validate_zip(content, settings.max_upload_size_mb)
    digest = hashlib.sha256(content).hexdigest()
    stored_filename = f"{uuid.uuid4().hex}{suffix}"
    path = safe_upload_dir() / stored_filename
    path.write_bytes(content)
    return {
        "original_filename": Path(file.filename or "upload").name,
        "stored_filename": stored_filename,
        "file_path": str(path),
        "file_type": suffix.lstrip("."),
        "file_size": len(content),
        "file_hash": digest,
    }


def store_upload_bytes(content: bytes, filename: str) -> dict:
    settings = get_settings()
    suffix = Path(filename or "upload.csv").suffix.lower() or ".csv"
    if suffix not in settings.allowed_extension_set:
        raise InvalidFileError(f"Unsupported file type: {suffix}")
    if len(content) > settings.max_upload_size_mb * 1024 * 1024:
        raise InvalidFileError("File exceeds configured upload size limit.")
    if suffix == ".zip":
        _validate_zip(content, settings.max_upload_size_mb)
    digest = hashlib.sha256(content).hexdigest()
    stored_filename = f"{uuid.uuid4().hex}{suffix}"
    path = safe_upload_dir() / stored_filename
    path.write_bytes(content)
    return {
        "original_filename": Path(filename or "upload.csv").name,
        "stored_filename": stored_filename,
        "file_path": str(path),
        "file_type": suffix.lstrip("."),
        "file_size": len(content),
        "file_hash": digest,
    }


def _validate_zip(content: bytes, max_upload_size_mb: int) -> None:
    try:
        with zipfile.ZipFile(BytesIO(content)) as archive:
            infos = archive.infolist()
            if len(infos) > 500:
                raise InvalidFileError("ZIP contains too many files.")
            total_uncompressed = 0
            for info in infos:
                name = Path(info.filename)
                if info.filename.startswith("/") or ".." in name.parts:
                    raise InvalidFileError("ZIP contains an unsafe path.")
                if info.file_size > max_upload_size_mb * 1024 * 1024:
                    raise InvalidFileError("ZIP member exceeds upload size limit.")
                total_uncompressed += info.file_size
            if total_uncompressed > max_upload_size_mb * 2 * 1024 * 1024:
                raise InvalidFileError("ZIP expands beyond the configured safety limit.")
    except zipfile.BadZipFile as exc:
        raise InvalidFileError("Invalid ZIP file.") from exc


def delete_file_safely(path: str) -> None:
    target = Path(path)
    uploads = safe_upload_dir().resolve()
    if target.exists() and str(target.resolve()).startswith(str(uploads)):
        target.unlink()
