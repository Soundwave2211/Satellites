from __future__ import annotations

from typing import Any


def build_telemetry_readiness(schema_report: Any, mapped_columns: list[str]) -> dict:
    groups = getattr(schema_report, "feature_groups", {}) or {}
    source_columns = [str(col) for col in getattr(schema_report, "source_columns", [])]
    lower_columns = {col.lower() for col in source_columns}

    def has_group(name: str) -> bool:
        return bool(groups.get(name))

    timestamp_found = "timestamp" in mapped_columns or has_group("timestamp")
    telemetry_values_found = any(has_group(name) for name in ["temperature", "voltage", "current", "battery", "attitude", "packet", "orbital"])
    anomaly_labels_found = "anomaly_label" in mapped_columns or has_group("anomaly_label")
    subsystem_columns_found = "subsystem_label" in mapped_columns or has_group("subsystem_label")
    battery_columns_found = any(has_group(name) for name in ["battery", "battery_voltage", "battery_temperature"]) or any("batt" in col for col in lower_columns)
    communication_columns_found = has_group("packet") or any(term in col for col in lower_columns for term in ["rssi", "snr", "packet", "radio"])
    adcs_columns_found = has_group("attitude") or any(term in col for col in lower_columns for term in ["gyro", "mag", "roll", "pitch", "yaw", "adcs"])
    rul_labels_found = any(term in col for col in lower_columns for term in ["rul", "remaining_useful_life", "cycle", "capacity", "soh"])

    long_format = {"parameter", "channel", "name", "metric"}.intersection(lower_columns) and {"value", "reading"}.intersection(lower_columns)
    wide_format = telemetry_values_found and not long_format
    if long_format:
        detected_format = "long-format telemetry"
    elif wide_format:
        detected_format = "wide-format telemetry"
    else:
        detected_format = "metadata or sparse telemetry"

    usable_columns = sorted({col for values in groups.values() for col in values})
    missing = []
    if not timestamp_found:
        missing.append("timestamp")
    if not telemetry_values_found:
        missing.append("numeric telemetry values")
    if not battery_columns_found:
        missing.append("battery/EPS channels")
    if not communication_columns_found:
        missing.append("communication packet or signal channels")
    if not adcs_columns_found:
        missing.append("ADCS attitude/orientation channels")
    if not anomaly_labels_found:
        missing.append("anomaly labels for supervised validation")
    if not subsystem_columns_found:
        missing.append("subsystem labels for supervised subsystem classification")
    if not rul_labels_found:
        missing.append("RUL/degradation labels")

    can_detect = telemetry_values_found
    can_classify = telemetry_values_found and anomaly_labels_found
    can_identify = subsystem_columns_found or battery_columns_found or communication_columns_found or adcs_columns_found
    can_estimate_failure_time = rul_labels_found

    diagnosable_faults = []
    if battery_columns_found:
        diagnosable_faults.append("battery/EPS thermal or electrical anomalies")
    if communication_columns_found:
        diagnosable_faults.append("communication or packet-link anomalies")
    if adcs_columns_found:
        diagnosable_faults.append("ADCS attitude-control anomalies")
    if not diagnosable_faults and telemetry_values_found:
        diagnosable_faults.append("generic unknown anomalies")

    limitations = []
    if not can_classify:
        limitations.append("Fault type classification is limited because labelled fault/anomaly columns were not found.")
    if not can_identify:
        limitations.append("Subsystem diagnosis may be weak; unknown subsystem will be shown when evidence is insufficient.")
    if not can_estimate_failure_time:
        limitations.append("Insufficient evidence to estimate time till serious failure.")

    return {
        "detected_format": detected_format,
        "timestamp_found": timestamp_found,
        "telemetry_values_found": telemetry_values_found,
        "anomaly_labels_found": anomaly_labels_found,
        "subsystem_columns_found": subsystem_columns_found,
        "battery_columns_found": battery_columns_found,
        "communication_columns_found": communication_columns_found,
        "adcs_columns_found": adcs_columns_found,
        "rul_labels_found": rul_labels_found,
        "usable_telemetry_columns": usable_columns[:80],
        "missing_important_columns": missing,
        "can_detect_anomalies": can_detect,
        "can_classify_fault_type": can_classify,
        "can_identify_subsystem": can_identify,
        "can_estimate_time_to_serious_failure": can_estimate_failure_time,
        "diagnosable_faults": diagnosable_faults,
        "limitations": limitations,
    }
