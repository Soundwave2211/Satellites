from __future__ import annotations

import io
import json
import zipfile
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Iterable


class FileKind(str, Enum):
    CSV = "csv"
    EXCEL = "excel"
    JSON = "json"
    PARQUET = "parquet"
    TEXT = "text"
    ZIP = "zip"
    UNKNOWN = "unknown"


class DataSource(str, Enum):
    ESA_ANOMALY = "ESA Anomaly Dataset"
    OPSSAT_AD = "OPSSAT-AD"
    NASA_SMAP_MSL = "NASA SMAP/MSL"
    NASA_BATTERY = "NASA Battery Dataset"
    TINYGS = "TinyGS Packets"
    SATNOGS_TELEMETRY = "SatNOGS Telemetry"
    SATNOGS_OBSERVATIONS = "SatNOGS Observations"
    CELESTRAK = "CelesTrak"
    CUSTOM = "Custom telemetry logs"


class DataType(str, Enum):
    TELEMETRY = "Telemetry"
    PACKET = "Packet data"
    ORBIT_CATALOGUE = "Orbit catalogue"
    SATELLITE_METADATA = "Satellite metadata"
    BATTERY_DEGRADATION = "Battery degradation"
    MISSION_HEALTH = "Mission health"
    GROUND_OBSERVATION = "Ground station observations"
    UNKNOWN = "Unknown"


@dataclass(frozen=True)
class FileDetection:
    filename: str
    kind: FileKind
    source: DataSource
    data_type: DataType
    confidence: float
    notes: list[str]


def detect_file_kind(filename: str, content: bytes | None = None) -> FileKind:
    suffix = Path(filename).suffix.lower()
    if suffix == ".csv":
        return FileKind.CSV
    if suffix in {".xlsx", ".xls"}:
        return FileKind.EXCEL
    if suffix == ".json":
        return FileKind.JSON
    if suffix == ".parquet":
        return FileKind.PARQUET
    if suffix in {".txt", ".log"}:
        return FileKind.TEXT
    if suffix == ".zip":
        return FileKind.ZIP
    if content:
        if zipfile.is_zipfile(io.BytesIO(content)):
            return FileKind.ZIP
        sample = content[:2048].lstrip()
        if sample.startswith((b"{", b"[")):
            try:
                json.loads(sample.decode("utf-8", errors="ignore"))
                return FileKind.JSON
            except Exception:
                pass
        if b"," in sample and b"\n" in sample:
            return FileKind.CSV
    return FileKind.UNKNOWN


def detect_source(filename: str, columns: Iterable[str]) -> tuple[DataSource, float, list[str]]:
    name = filename.lower()
    clean_columns = {str(col).lower() for col in columns}
    joined = " ".join(clean_columns)
    notes: list[str] = []

    if "esa" in name or {"channel", "anomaly", "segment"}.issubset(clean_columns):
        return DataSource.ESA_ANOMALY, 0.85, ["ESA-like channel/anomaly segment fields detected."]
    if "battery" in name or any(term in joined for term in ["cycle", "charge", "discharge", "impedance"]):
        return DataSource.NASA_BATTERY, 0.8, ["Battery degradation or charge/discharge fields detected."]
    if "satcat" in name or {"norad_cat_id", "object_name", "apogee", "perigee"}.intersection(clean_columns):
        return DataSource.CELESTRAK, 0.9, ["Catalogue/orbit fields detected."]
    health_signature = any(term in joined for term in ["battery", "voltage", "current", "temperature", "gyro", "attitude"])
    if "tinygs" in name or (any(term in joined for term in ["rssi", "snr", "packet"]) and not health_signature):
        return DataSource.TINYGS, 0.65, ["Packet/radio fields detected."]
    if "satnogs" in name or any(term in joined for term in ["transmitter", "observation", "ground_station"]):
        return DataSource.SATNOGS_OBSERVATIONS, 0.7, ["Observation or ground station fields detected."]
    if "smap" in name or "msl" in name:
        return DataSource.NASA_SMAP_MSL, 0.7, ["NASA mission name detected in filename."]
    if "opssat" in name:
        return DataSource.OPSSAT_AD, 0.7, ["OPSSAT name detected in filename."]
    notes.append("No known public source signature detected; treating as custom telemetry.")
    return DataSource.CUSTOM, 0.45, notes


def detect_data_type(columns: Iterable[str]) -> tuple[DataType, float]:
    clean = {str(col).lower() for col in columns}
    joined = " ".join(clean)
    if {"norad_cat_id", "object_name"}.intersection(clean) or any(term in joined for term in ["apogee", "perigee", "inclination"]):
        return DataType.ORBIT_CATALOGUE, 0.9
    health_terms = ["temperature", "temp", "voltage", "current", "battery", "gyro", "attitude", "soc"]
    packet_terms = ["rssi", "snr", "packet", "frame", "uplink", "downlink"]
    health_hits = sum(1 for term in health_terms if term in joined)
    packet_hits = sum(1 for term in packet_terms if term in joined)
    if health_hits >= 3:
        return DataType.TELEMETRY, 0.84
    if any(term in joined for term in ["battery", "charge", "discharge", "soc", "impedance"]):
        return DataType.BATTERY_DEGRADATION, 0.82
    if packet_hits:
        return DataType.PACKET, 0.78
    if any(term in joined for term in ["ground", "station", "observation", "pass"]):
        return DataType.GROUND_OBSERVATION, 0.72
    if any(term in joined for term in ["owner", "launch", "object_type"]):
        return DataType.SATELLITE_METADATA, 0.75
    if health_hits:
        return DataType.TELEMETRY, 0.75
    if any(term in joined for term in ["anomaly", "fault", "health", "label"]):
        return DataType.MISSION_HEALTH, 0.7
    return DataType.UNKNOWN, 0.2


def build_detection(filename: str, kind: FileKind, columns: Iterable[str]) -> FileDetection:
    source, source_confidence, source_notes = detect_source(filename, columns)
    data_type, type_confidence = detect_data_type(columns)
    confidence = round((source_confidence + type_confidence) / 2, 3)
    return FileDetection(
        filename=filename,
        kind=kind,
        source=source,
        data_type=data_type,
        confidence=confidence,
        notes=source_notes,
    )
