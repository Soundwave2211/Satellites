from __future__ import annotations

import io
import zipfile
from pathlib import Path
from typing import List, Tuple

import pandas as pd

from .file_detection import DataType, FileDetection, FileKind, build_detection, detect_file_kind
from .schema_mapper import SchemaReport, map_to_common_schema


MAX_ROWS_PER_FILE = 5000
MAX_TOTAL_ROWS = 25000
MAX_NESTED_ESA_ZIP_BYTES = 25 * 1024 * 1024
TRAINING_DATA_TYPES = {DataType.TELEMETRY, DataType.MISSION_HEALTH, DataType.BATTERY_DEGRADATION, DataType.PACKET}


def _read_csv_bytes(data: bytes, name: str) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(data), nrows=MAX_ROWS_PER_FILE)


def _limit_combined_rows(frame: pd.DataFrame, limit: int = MAX_TOTAL_ROWS) -> pd.DataFrame:
    if len(frame) <= limit:
        return frame.reset_index(drop=True)
    if "source_file" not in frame.columns:
        step = max(1, len(frame) // limit)
        return frame.iloc[::step].head(limit).reset_index(drop=True)
    sources = list(frame["source_file"].astype(str).dropna().unique())
    if not sources:
        return frame.head(limit).reset_index(drop=True)
    per_source = max(1, limit // len(sources))
    selected = []
    for source in sources:
        group = frame[frame["source_file"].astype(str) == source]
        if len(group) <= per_source:
            selected.append(group)
            continue
        step = max(1, len(group) // per_source)
        selected.append(group.iloc[::step].head(per_source))
    combined = pd.concat(selected, ignore_index=True, sort=False)
    if len(combined) < limit:
        remaining = frame.drop(index=combined.index, errors="ignore").head(limit - len(combined))
        combined = pd.concat([combined, remaining], ignore_index=True, sort=False)
    return combined.head(limit).reset_index(drop=True)


def _read_text_bytes(data: bytes) -> pd.DataFrame:
    lines = [line.strip() for line in data.decode("utf-8", errors="ignore").splitlines() if line.strip()]
    rows = []
    for i, line in enumerate(lines[:MAX_ROWS_PER_FILE]):
        if "," in line:
            parts = [p.strip() for p in line.split(",")]
            rows.append({"timestamp": parts[0] if parts else i, "message": line, "value": parts[-1] if parts else line})
        else:
            rows.append({"timestamp": i, "message": line})
    return pd.DataFrame(rows)


def _read_json_bytes(data: bytes) -> pd.DataFrame:
    payload = pd.read_json(io.BytesIO(data))
    if isinstance(payload, pd.Series):
        payload = payload.to_frame().T
    return pd.json_normalize(payload.to_dict(orient="records")).head(MAX_ROWS_PER_FILE)


def _read_upload_bytes(data: bytes, filename: str) -> tuple[pd.DataFrame, FileKind]:
    kind = detect_file_kind(filename, data)
    if kind == FileKind.CSV:
        return _read_csv_bytes(data, filename), kind
    if kind == FileKind.EXCEL:
        return pd.read_excel(io.BytesIO(data), nrows=MAX_ROWS_PER_FILE), kind
    if kind == FileKind.JSON:
        return _read_json_bytes(data), kind
    if kind == FileKind.PARQUET:
        return pd.read_parquet(io.BytesIO(data)).head(MAX_ROWS_PER_FILE), kind
    if kind == FileKind.TEXT:
        return _read_text_bytes(data), kind
    raise ValueError(f"Unsupported or unknown file type for {filename}.")


def _read_zip(path: Path) -> List[Tuple[str, pd.DataFrame]]:
    if _is_esa_mission_zip(path):
        return _read_esa_mission_zip(path)
    frames: List[Tuple[str, pd.DataFrame]] = []
    with zipfile.ZipFile(path) as zf:
        for name in zf.namelist():
            lower = name.lower()
            if name.endswith("/") or "__macosx" in lower:
                continue
            if lower.endswith(".csv"):
                with zf.open(name) as fh:
                    frames.append((f"{path.name}:{name}", pd.read_csv(fh, nrows=MAX_ROWS_PER_FILE)))
            elif lower.endswith(".parquet"):
                try:
                    with zf.open(name) as fh:
                        frames.append((f"{path.name}:{name}", pd.read_parquet(io.BytesIO(fh.read()))))
                except Exception:
                    continue
            if len(frames) >= 8:
                break
    return frames


def _is_esa_mission_zip(path: Path) -> bool:
    if "esa-mission" not in path.name.lower():
        return False
    try:
        with zipfile.ZipFile(path) as zf:
            names = {name.lower() for name in zf.namelist()}
            return any(name.endswith("/labels.csv") for name in names) and any("/channels/channel_" in name and name.endswith(".zip") for name in names)
    except Exception:
        return False


def _read_esa_mission_zip(path: Path) -> List[Tuple[str, pd.DataFrame]]:
    """Read ESA mission anomaly archives into a long telemetry table.

    The ESA files contain metadata CSVs plus nested zipped pickled pandas
    DataFrames for each channel. We sample channel time series so local
    training stays bounded while preserving anomaly labels where available.
    """
    frames: List[Tuple[str, pd.DataFrame]] = []
    with zipfile.ZipFile(path) as zf:
        root = path.stem
        labels = _read_optional_csv(zf, f"{root}/labels.csv")
        channels = _read_optional_csv(zf, f"{root}/channels.csv")
        anomaly_types = _read_optional_csv(zf, f"{root}/anomaly_types.csv")
        channel_meta = channels.set_index("Channel").to_dict("index") if not channels.empty and "Channel" in channels else {}
        anomaly_meta = anomaly_types.set_index("ID").to_dict("index") if not anomaly_types.empty and "ID" in anomaly_types else {}
        channel_files = [name for name in zf.namelist() if f"{root}/channels/channel_" in name and name.endswith(".zip")]
        target_channels = _prioritise_esa_channels(channel_files, labels, limit=4)
        rows: list[pd.DataFrame] = []
        for channel_zip in target_channels:
            info = zf.getinfo(channel_zip)
            if info.file_size > MAX_NESTED_ESA_ZIP_BYTES:
                continue
            channel_name = Path(channel_zip).stem
            try:
                channel_df = _read_nested_pickled_dataframe(zf, channel_zip)
            except Exception:
                continue
            if channel_df.empty:
                continue
            value_col = channel_df.columns[0]
            sampled = _sample_timeseries(channel_df, MAX_ROWS_PER_FILE // max(len(target_channels), 1))
            out = pd.DataFrame(
                {
                    "timestamp": sampled.index,
                    "channel": channel_name,
                    "value": pd.to_numeric(sampled[value_col], errors="coerce"),
                    "satellite_id": root,
                    "source_file": f"{path.name}:{channel_zip}",
                }
            )
            meta = channel_meta.get(channel_name, {})
            out["subsystem_label"] = meta.get("Subsystem", pd.NA)
            out["physical_unit"] = meta.get("Physical Unit", pd.NA)
            out["telemetry_group"] = meta.get("Group", pd.NA)
            out["target_channel"] = meta.get("Target", pd.NA)
            out["anomaly_label"] = 0
            out["error_type"] = pd.NA
            _apply_esa_labels(out, labels, anomaly_meta, channel_name)
            rows.append(out)
        if rows:
            combined = pd.concat(rows, ignore_index=True, sort=False).head(MAX_ROWS_PER_FILE)
            frames.append((f"{path.name}:esa_channel_telemetry", combined))
    return frames


def _read_optional_csv(zf: zipfile.ZipFile, name: str) -> pd.DataFrame:
    if name not in zf.namelist():
        return pd.DataFrame()
    with zf.open(name) as handle:
        return pd.read_csv(handle)


def _read_nested_pickled_dataframe(zf: zipfile.ZipFile, nested_zip_name: str) -> pd.DataFrame:
    with zipfile.ZipFile(io.BytesIO(zf.read(nested_zip_name))) as nested:
        member = nested.namelist()[0]
        return pd.read_pickle(io.BytesIO(nested.read(member)))


def _prioritise_esa_channels(channel_files: list[str], labels: pd.DataFrame, limit: int) -> list[str]:
    labelled = set(labels["Channel"].astype(str)) if not labels.empty and "Channel" in labels else set()
    labelled_files = [name for name in channel_files if Path(name).stem in labelled]
    other_files = [name for name in channel_files if Path(name).stem not in labelled]
    return (labelled_files + other_files)[:limit]


def _sample_timeseries(df: pd.DataFrame, max_rows: int) -> pd.DataFrame:
    if len(df) <= max_rows:
        return df
    step = max(1, len(df) // max_rows)
    return df.iloc[::step].head(max_rows)


def _apply_esa_labels(out: pd.DataFrame, labels: pd.DataFrame, anomaly_meta: dict, channel_name: str) -> None:
    if labels.empty or not {"ID", "Channel", "StartTime", "EndTime"}.issubset(labels.columns):
        return
    timestamps = pd.to_datetime(out["timestamp"], errors="coerce", utc=True)
    channel_labels = labels[labels["Channel"].astype(str) == channel_name]
    for _, label in channel_labels.iterrows():
        start = pd.to_datetime(label["StartTime"], errors="coerce", utc=True)
        end = pd.to_datetime(label["EndTime"], errors="coerce", utc=True)
        if pd.isna(start) or pd.isna(end):
            continue
        mask = (timestamps >= start) & (timestamps <= end)
        if not mask.any():
            continue
        out.loc[mask, "anomaly_label"] = 1
        meta = anomaly_meta.get(str(label["ID"]), {})
        out.loc[mask, "error_type"] = meta.get("Category") or meta.get("Class") or label["ID"]


def _read_zip_upload(data: bytes, filename: str) -> tuple[pd.DataFrame, FileDetection]:
    frames: list[pd.DataFrame] = []
    detections: list[FileDetection] = []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for name in zf.namelist():
            if name.endswith("/") or "__macosx" in name.lower():
                continue
            with zf.open(name) as fh:
                content = fh.read()
            try:
                df, kind = _read_upload_bytes(content, name)
            except Exception:
                continue
            df["source_file"] = name
            frames.append(df)
            detections.append(build_detection(name, kind, df.columns))
            if sum(len(frame) for frame in frames) >= MAX_ROWS_PER_FILE:
                break
    if not frames:
        raise ValueError(f"No supported log files were found inside {filename}.")
    combined = pd.concat(frames, ignore_index=True, sort=False).head(MAX_ROWS_PER_FILE)
    primary = detections[0]
    if len(detections) > 1:
        primary = FileDetection(
            filename=filename,
            kind=FileKind.ZIP,
            source=primary.source,
            data_type=primary.data_type,
            confidence=max(d.confidence for d in detections),
            notes=[f"ZIP contained {len(detections)} supported log files."] + primary.notes,
        )
    return combined, primary


def load_raw_datasets(raw_dir: str | Path) -> tuple[pd.DataFrame, List[SchemaReport]]:
    raw_path = Path(raw_dir)
    frames = []
    reports: List[SchemaReport] = []
    if not raw_path.exists():
        return pd.DataFrame(), reports

    sources: List[Tuple[str, pd.DataFrame]] = []
    for path in sorted(raw_path.iterdir()):
        try:
            if path.suffix.lower() == ".csv":
                sources.append((path.name, pd.read_csv(path, nrows=MAX_ROWS_PER_FILE)))
            elif path.suffix.lower() == ".parquet":
                sources.append((path.name, pd.read_parquet(path)))
            elif path.suffix.lower() == ".zip":
                sources.extend(_read_zip(path))
        except Exception:
            continue

    for source_name, df in sources:
        if df.empty:
            continue
        detection = build_detection(source_name, FileKind.CSV, df.columns)
        if detection.data_type not in TRAINING_DATA_TYPES:
            reports.append(
                SchemaReport(
                    source_columns=list(df.columns),
                    warnings=[
                        f"Skipped {source_name}: {detection.data_type.value} is context data, not health telemetry for anomaly training."
                    ],
                )
            )
            continue
        mapped, report = map_to_common_schema(df)
        mapped["source_file"] = source_name
        mapped["source_data_type"] = detection.data_type.value
        mapped["source_kind"] = detection.source.value
        frames.append(mapped)
        reports.append(report)

    if not frames:
        return pd.DataFrame(), reports
    combined = pd.concat(frames, ignore_index=True, sort=False)
    return _limit_combined_rows(combined), reports


def load_processed_datasets(processed_root: str | Path = "backend/data/processed") -> tuple[pd.DataFrame, List[SchemaReport]]:
    root = Path(processed_root)
    frames = []
    reports: List[SchemaReport] = []
    if not root.exists():
        return pd.DataFrame(), reports
    parquet_stems = {path.with_suffix("").as_posix() for path in root.rglob("*.parquet")}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name.endswith(".metadata.json"):
            continue
        if path.suffix.lower() == ".csv" and path.with_suffix("").as_posix() in parquet_stems:
            continue
        try:
            if path.suffix.lower() == ".parquet":
                df = pd.read_parquet(path).head(MAX_ROWS_PER_FILE)
            elif path.suffix.lower() == ".csv":
                df = pd.read_csv(path, nrows=MAX_ROWS_PER_FILE)
            else:
                continue
            mapped, report = map_to_common_schema(df)
            mapped["source_file"] = str(path)
            frames.append(mapped)
            reports.append(report)
        except Exception:
            continue
    if not frames:
        return pd.DataFrame(), reports
    combined = pd.concat(frames, ignore_index=True, sort=False)
    return _limit_combined_rows(combined), reports


def load_upload(file_bytes: bytes, filename: str = "upload.csv") -> tuple[pd.DataFrame, SchemaReport, FileDetection]:
    kind = detect_file_kind(filename, file_bytes)
    if kind == FileKind.ZIP:
        df, detection = _read_zip_upload(file_bytes, filename)
    else:
        df, kind = _read_upload_bytes(file_bytes, filename)
        detection = build_detection(filename, kind, df.columns)
    mapped, report = map_to_common_schema(df)
    return mapped, report, detection
