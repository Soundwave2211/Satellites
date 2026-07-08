from __future__ import annotations

from typing import Dict
from pathlib import Path

from .ai.inference.predict import predict_dataframe_upload


def predict_upload(
    file_bytes: bytes,
    satellite_type: str,
    saved_dir: str | Path,
    raw_dir: str | Path,
    processed_dir: str | Path,
    filename: str = "upload",
) -> Dict:
    return predict_dataframe_upload(file_bytes, satellite_type, saved_dir, raw_dir, processed_dir, filename)
