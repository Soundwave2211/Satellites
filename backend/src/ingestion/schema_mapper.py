from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

import pandas as pd

from ..file_detection import DataType
from ..preprocessing import clean_for_training, long_to_wide
from ..quality.data_quality import generate_quality_report
from ..schema_mapper import map_to_common_schema
from .file_detector import classify_custom_columns


def _first(columns: Iterable[str], *terms: str) -> str | None:
    for col in columns:
        clean = str(col).lower()
        if any(term in clean for term in terms):
            return str(col)
    return None


def map_orbit(df: pd.DataFrame, source: str) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["satellite_name"] = df.get(_first(df.columns, "object_name", "name", "satellite"), pd.NA)
    out["satellite_id"] = df.get(_first(df.columns, "object_id", "norad", "satellite"), out["satellite_name"])
    out["norad_id"] = df.get(_first(df.columns, "norad"), pd.NA)
    out["epoch"] = df.get(_first(df.columns, "epoch"), pd.NA)
    for target, terms in {
        "inclination": ("inclination", "incl"),
        "eccentricity": ("eccentricity", "ecc"),
        "mean_motion": ("mean_motion",),
        "period": ("period",),
        "apogee": ("apogee",),
        "perigee": ("perigee",),
        "raan": ("raan",),
        "argument_of_perigee": ("arg", "perigee"),
        "mean_anomaly": ("mean_anomaly",),
    }.items():
        col = _first(df.columns, *terms)
        out[target] = pd.to_numeric(df[col], errors="coerce") if col else pd.NA
    out["source"] = source
    return out


def map_catalogue(df: pd.DataFrame, source: str) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["satellite_name"] = df.get(_first(df.columns, "object_name", "name"), pd.NA)
    out["satellite_id"] = df.get(_first(df.columns, "object_id", "norad"), out["satellite_name"])
    out["norad_id"] = df.get(_first(df.columns, "norad"), pd.NA)
    out["object_type"] = df.get(_first(df.columns, "object_type", "type"), pd.NA)
    out["launch_date"] = df.get(_first(df.columns, "launch_date"), pd.NA)
    out["country"] = df.get(_first(df.columns, "owner", "country"), pd.NA)
    out["operator"] = df.get(_first(df.columns, "operator", "owner"), pd.NA)
    out["launch_site"] = df.get(_first(df.columns, "launch_site"), pd.NA)
    out["decay_date"] = df.get(_first(df.columns, "decay_date"), pd.NA)
    out["source"] = source
    return out


def map_packets(df: pd.DataFrame, source: str) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["timestamp"] = df.get(_first(df.columns, "timestamp", "time", "date"), pd.NA)
    out["satellite_id"] = df.get(_first(df.columns, "satellite", "norad", "sat_id"), pd.NA)
    out["satellite_name"] = df.get(_first(df.columns, "satellite_name", "name"), pd.NA)
    out["callsign"] = df.get(_first(df.columns, "callsign", "call"), pd.NA)
    out["ground_station"] = df.get(_first(df.columns, "ground_station", "station"), pd.NA)
    for target, terms in {"rssi": ("rssi",), "snr": ("snr",), "frequency": ("frequency", "freq")}.items():
        col = _first(df.columns, *terms)
        out[target] = pd.to_numeric(df[col], errors="coerce") if col else pd.NA
    out["packet_text"] = df.get(_first(df.columns, "packet", "frame", "message"), pd.NA)
    out["decoded_payload"] = df.get(_first(df.columns, "payload", "decoded"), pd.NA)
    out["packet_status"] = df.get(_first(df.columns, "status"), pd.NA)
    out["source"] = source
    out["raw_file"] = df.get("source_file", pd.NA)
    out["row_id"] = range(len(out))
    return out


def map_battery(df: pd.DataFrame, source: str) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["timestamp"] = df.get(_first(df.columns, "timestamp", "time", "date"), pd.NA)
    for target, terms in {
        "cycle": ("cycle",),
        "voltage": ("volt", "voltage"),
        "current": ("current", "amp"),
        "temperature": ("temp", "temperature"),
        "capacity": ("capacity",),
        "charge_current": ("charge_current", "charge"),
        "discharge_current": ("discharge_current", "discharge"),
        "health_indicator": ("health", "soh", "capacity"),
    }.items():
        col = _first(df.columns, *terms)
        out[target] = pd.to_numeric(df[col], errors="coerce") if col else pd.NA
    out["source"] = source
    out["raw_file"] = df.get("source_file", pd.NA)
    out["row_id"] = range(len(out))
    return out


def map_observations(df: pd.DataFrame, source: str) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["observation_id"] = df.get(_first(df.columns, "id", "observation"), pd.NA)
    out["timestamp_start"] = df.get(_first(df.columns, "start", "timestamp"), pd.NA)
    out["timestamp_end"] = df.get(_first(df.columns, "end"), pd.NA)
    out["satellite_id"] = df.get(_first(df.columns, "satellite", "norad"), pd.NA)
    out["satellite_name"] = df.get(_first(df.columns, "satellite_name", "name"), pd.NA)
    out["ground_station"] = df.get(_first(df.columns, "ground_station", "station"), pd.NA)
    out["transmitter"] = df.get(_first(df.columns, "transmitter"), pd.NA)
    col = _first(df.columns, "frequency", "freq")
    out["frequency"] = pd.to_numeric(df[col], errors="coerce") if col else pd.NA
    out["status"] = df.get(_first(df.columns, "status"), pd.NA)
    out["decoded"] = df.get(_first(df.columns, "decoded"), pd.NA)
    out["waterfall_status"] = df.get(_first(df.columns, "waterfall"), pd.NA)
    out["source"] = source
    return out


def map_telemetry(df: pd.DataFrame, source: str, raw_file: str) -> tuple[pd.DataFrame, dict]:
    if {"timestamp", "channel", "value"}.issubset({str(c).lower() for c in df.columns}):
        column_map = {str(c).lower(): c for c in df.columns}
        wide = long_to_wide(df.rename(columns={column_map["timestamp"]: "timestamp", column_map["channel"]: "channel", column_map["value"]: "value"}))
        mapped, report = map_to_common_schema(wide)
    else:
        mapped, report = map_to_common_schema(df)
    mapped["source"] = source
    mapped["raw_file"] = raw_file
    mapped["row_id"] = range(len(mapped))
    return mapped, {"schema_report": report.__dict__, "custom_column_groups": classify_custom_columns(df.columns)}


def map_dataframe_to_internal(df: pd.DataFrame, data_type: DataType, source_name: str, raw_file: str) -> tuple[pd.DataFrame, dict]:
    metadata: dict = {"source_name": source_name, "raw_file": raw_file, "data_type": data_type.value}
    if data_type == DataType.ORBIT_CATALOGUE:
        out = map_orbit(df, source_name)
    elif data_type == DataType.SATELLITE_METADATA:
        out = map_catalogue(df, source_name)
    elif data_type == DataType.PACKET:
        out = map_packets(df, source_name)
    elif data_type == DataType.BATTERY_DEGRADATION:
        out = map_battery(df, source_name)
    elif data_type == DataType.GROUND_OBSERVATION:
        out = map_observations(df, source_name)
    else:
        out, extra = map_telemetry(df, source_name, raw_file)
        metadata.update(extra)
    cleaned, preprocessing_report = clean_for_training(out)
    quality = generate_quality_report(cleaned)
    metadata["preprocessing_report"] = preprocessing_report.to_dict()
    metadata["quality_report"] = quality.to_dict()
    metadata["columns"] = list(cleaned.columns)
    metadata["sample_rows"] = json.loads(cleaned.head(5).to_json(orient="records", date_format="iso"))
    return cleaned, metadata
