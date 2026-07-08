from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional

import pandas as pd

from backend.src.core.config_loader import telemetry_aliases


FEATURE_GROUPS = {
    "timestamp": ["time", "timestamp", "date", "datetime", "utc"],
    "satellite_id": ["satellite", "sat_id", "spacecraft", "object_id", "norad", "channel"],
    "temperature": ["temp", "temperature", "thermal", "degc", "celsius"],
    "voltage": ["volt", "voltage", "vbat", "bus_v"],
    "current": ["curr", "current", "amp", "draw"],
    "battery": ["battery", "batt", "soc", "charge", "discharge"],
    "attitude": ["attitude", "gyro", "mag", "quaternion", "roll", "pitch", "yaw", "adcs"],
    "packet": ["packet", "radio", "rssi", "snr", "signal", "loss", "link", "uplink", "downlink"],
    "orbital": ["period", "inclination", "apogee", "perigee", "raan", "eccentricity", "orbit"],
    "subsystem_label": ["subsystem", "affected_part", "component"],
    "anomaly_label": ["anomaly", "is_anomaly", "fault", "label", "target", "class"],
    "error_type": ["error_type", "fault_type", "anomaly_type", "failure", "diagnosis"],
}

for _group, _aliases in telemetry_aliases().items():
    FEATURE_GROUPS.setdefault(_group, [])
    FEATURE_GROUPS[_group] = list(dict.fromkeys([*FEATURE_GROUPS[_group], *_aliases]))


COMMON_COLUMNS = [
    "timestamp",
    "satellite_id",
    "temperature_mean",
    "voltage_mean",
    "current_mean",
    "battery_level",
    "battery_temperature",
    "attitude_error",
    "packet_loss",
    "signal_strength",
    "orbital_period",
    "subsystem_label",
    "anomaly_label",
    "error_type",
]


@dataclass
class SchemaReport:
    source_columns: List[str]
    mapped_columns: Dict[str, str] = field(default_factory=dict)
    feature_groups: Dict[str, List[str]] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)


def _normalise_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(name).strip().lower()).strip("_")


def _matches_keyword(clean: str, keyword: str) -> bool:
    tokens = clean.split("_")
    if keyword in tokens:
        return True
    if len(keyword) <= 3:
        return False
    return keyword in clean


def _find_first(columns: Iterable[str], keywords: Iterable[str]) -> Optional[str]:
    normalised = {col: _normalise_name(col) for col in columns}
    for col, clean in normalised.items():
        if any(_matches_keyword(clean, key) for key in keywords):
            return col
    return None


def group_columns(df: pd.DataFrame) -> Dict[str, List[str]]:
    groups: Dict[str, List[str]] = {name: [] for name in FEATURE_GROUPS}
    for col in df.columns:
        clean = _normalise_name(col)
        for group, keywords in FEATURE_GROUPS.items():
            if any(_matches_keyword(clean, key) for key in keywords):
                groups[group].append(col)
    return groups


def map_to_common_schema(df: pd.DataFrame) -> tuple[pd.DataFrame, SchemaReport]:
    """Map varied satellite datasets into a stable internal schema.

    The mapper is intentionally heuristic. Dataset-specific parsers can be
    added later, but this fallback handles telemetry, packet, anomaly segment,
    and catalogue-like files without claiming false certainty.
    """
    original_columns = list(df.columns)
    groups = group_columns(df)
    out = pd.DataFrame(index=df.index)
    report = SchemaReport(source_columns=original_columns, feature_groups=groups)

    def assign(target: str, source: Optional[str]) -> None:
        if source and source in df.columns:
            out[target] = df[source]
            report.mapped_columns[target] = source

    assign("timestamp", _find_first(df.columns, FEATURE_GROUPS["timestamp"]))
    assign("satellite_id", _find_first(df.columns, FEATURE_GROUPS["satellite_id"]))
    assign("subsystem_label", _find_first(df.columns, FEATURE_GROUPS["subsystem_label"]))
    assign("error_type", _find_first(df.columns, FEATURE_GROUPS["error_type"]))

    anomaly_source = _find_first(df.columns, FEATURE_GROUPS["anomaly_label"])
    if anomaly_source:
        out["anomaly_label"] = df[anomaly_source]
        report.mapped_columns["anomaly_label"] = anomaly_source

    numeric_df = df.apply(pd.to_numeric, errors="coerce")

    def numeric_mean(target: str, candidates: List[str], fallback: Optional[str] = None) -> None:
        usable = list(dict.fromkeys([c for c in candidates if c in numeric_df.columns and numeric_df[c].notna().any()]))
        if usable:
            out[target] = numeric_df[usable].mean(axis=1)
            report.mapped_columns[target] = ", ".join(usable[:6])
        elif fallback and fallback in numeric_df.columns:
            out[target] = numeric_df[fallback]
            report.mapped_columns[target] = fallback

    numeric_mean("temperature_mean", groups["temperature"])
    numeric_mean("voltage_mean", groups["voltage"] + groups.get("battery_voltage", []))
    numeric_mean("current_mean", groups["current"])
    numeric_mean("battery_level", [c for c in groups["battery"] if "temp" not in _normalise_name(c)])
    numeric_mean("battery_temperature", groups["temperature"] + groups["battery"] + groups.get("battery_temperature", []))
    numeric_mean("attitude_error", groups["attitude"])
    numeric_mean("packet_loss", [c for c in groups["packet"] if any(k in _normalise_name(c) for k in ["loss", "fail", "drop"])])
    numeric_mean("signal_strength", [c for c in groups["packet"] if any(k in _normalise_name(c) for k in ["rssi", "snr", "signal"])])
    numeric_mean("orbital_period", groups["orbital"])

    if "value" in numeric_df.columns and not any(c in out for c in ["temperature_mean", "voltage_mean", "current_mean"]):
        out["generic_telemetry_value"] = numeric_df["value"]
        report.mapped_columns["generic_telemetry_value"] = "value"

    for col in numeric_df.columns:
        clean = _normalise_name(col)
        if col not in report.mapped_columns.values() and clean not in {_normalise_name(c) for c in out.columns}:
            out[f"raw_{clean}"] = numeric_df[col]

    if "timestamp" in out:
        out["timestamp"] = pd.to_datetime(out["timestamp"], errors="coerce")
    else:
        out["timestamp"] = pd.date_range("2026-01-01", periods=len(out), freq="min")
        report.warnings.append("No timestamp column found; generated a sequential timestamp.")

    if "satellite_id" not in out:
        out["satellite_id"] = "unknown_satellite"

    for col in COMMON_COLUMNS:
        if col not in out:
            out[col] = pd.NA

    return out, report
