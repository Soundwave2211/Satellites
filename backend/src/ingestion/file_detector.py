from __future__ import annotations

from pathlib import Path
from typing import Iterable

from ..file_detection import DataSource, DataType, FileDetection, FileKind, build_detection, detect_file_kind


def detect_path_kind(path: str | Path) -> FileKind | str:
    p = Path(path)
    if p.is_dir():
        return "folder"
    content = p.read_bytes()[:4096] if p.exists() and p.is_file() else None
    return detect_file_kind(p.name, content)


def infer_source_from_path(path: str | Path, columns: Iterable[str] = ()) -> FileDetection:
    p = Path(path)
    kind = detect_file_kind(p.name, p.read_bytes()[:4096] if p.exists() and p.is_file() else None)
    return build_detection(str(p), kind, columns)


def classify_custom_columns(columns: Iterable[str]) -> dict[str, list[str]]:
    groups = {
        "timestamp": [],
        "satellite_id": [],
        "temperature": [],
        "voltage": [],
        "current": [],
        "battery": [],
        "solar": [],
        "communication": [],
        "adcs": [],
        "obc": [],
        "payload": [],
        "propulsion": [],
        "status": [],
        "unknown_numerical": [],
        "unknown_categorical": [],
    }
    keywords = {
        "timestamp": ["time", "timestamp", "date", "datetime", "utc"],
        "satellite_id": ["satellite", "sat_id", "spacecraft", "norad", "object_id"],
        "temperature": ["temp", "temperature", "therm", "degc", "celsius"],
        "voltage": ["volt", "voltage", "vbat", "bus_v", "battery_v"],
        "current": ["current", "amp", "amps", "i_bat", "ibus"],
        "battery": ["battery", "batt", "bat"],
        "solar": ["solar", "panel", "pv", "array"],
        "communication": ["rssi", "snr", "packet", "downlink", "uplink", "radio", "antenna"],
        "adcs": ["gyro", "magnetometer", "mag", "wheel", "reaction", "attitude", "sun_sensor", "star_tracker"],
        "obc": ["cpu", "memory", "reset", "reboot", "processor", "storage"],
        "payload": ["payload", "camera", "sensor"],
        "propulsion": ["thruster", "propellant", "valve", "pressure"],
        "status": ["status", "flag", "error", "fault", "mode"],
    }
    for column in columns:
        clean = str(column).lower().replace("-", "_").replace(" ", "_")
        matched = False
        for group, terms in keywords.items():
            if any(term in clean for term in terms):
                groups[group].append(str(column))
                matched = True
        if not matched:
            groups["unknown_categorical"].append(str(column))
    return groups


__all__ = [
    "DataSource",
    "DataType",
    "FileDetection",
    "FileKind",
    "build_detection",
    "classify_custom_columns",
    "detect_file_kind",
    "detect_path_kind",
    "infer_source_from_path",
]
