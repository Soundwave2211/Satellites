from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd


@dataclass
class DatasetCapabilities:
    has_anomaly_labels: bool
    has_fault_labels: bool
    has_subsystem_labels: bool
    has_rul_labels: bool
    has_battery_degradation_labels: bool
    anomaly_column: str | None
    fault_column: str | None
    subsystem_column: str | None
    rul_column: str | None
    battery_health_column: str | None

    def to_dict(self) -> dict:
        return asdict(self)


def _find(df: pd.DataFrame, terms: list[str]) -> str | None:
    for col in df.columns:
        clean = str(col).lower()
        if any(term in clean for term in terms) and df[col].notna().any():
            return str(col)
    return None


def detect_dataset_capabilities(df: pd.DataFrame) -> DatasetCapabilities:
    anomaly = _find(df, ["anomaly_label", "is_anomaly", "anomaly", "fault_flag", "label"])
    fault = _find(df, ["error_type", "fault_type", "failure_type", "diagnosis"])
    subsystem = _find(df, ["subsystem_label", "subsystem", "affected_part", "component"])
    rul = _find(df, ["rul", "remaining_useful_life", "time_to_failure", "cycles_to_failure"])
    battery_health = _find(df, ["capacity", "soh", "state_of_health", "health_indicator"])
    return DatasetCapabilities(
        has_anomaly_labels=anomaly is not None,
        has_fault_labels=fault is not None,
        has_subsystem_labels=subsystem is not None,
        has_rul_labels=rul is not None,
        has_battery_degradation_labels=battery_health is not None,
        anomaly_column=anomaly,
        fault_column=fault,
        subsystem_column=subsystem,
        rul_column=rul,
        battery_health_column=battery_health,
    )

