from __future__ import annotations

from backend.src.data_loader import load_processed_datasets, load_raw_datasets
from backend.src.ai.training.dataset_detection import detect_dataset_capabilities


def training_readiness() -> dict:
    df, reports = load_processed_datasets()
    source = "processed import datasets"
    if df.empty:
        df, reports = load_raw_datasets("data/raw")
        source = "raw datasets"

    if df.empty:
        return {
            "datasets_loaded": 0,
            "source": "none",
            "telemetry_rows": 0,
            "anomaly_labels": 0,
            "subsystem_labels": 0,
            "models": {
                "unsupervised anomaly detection": {"enabled": False, "reason": "No telemetry rows found."},
                "fault classifier": {"enabled": False, "reason": "No labelled fault/anomaly data found."},
                "RUL model": {"enabled": False, "reason": "No degradation or RUL labels found."},
            },
            "warnings": ["Import or upload telemetry datasets before training."],
        }

    capabilities = detect_dataset_capabilities(df)
    anomaly_labels = int(df[capabilities.anomaly_column].notna().sum()) if capabilities.anomaly_column else 0
    subsystem_labels = int(df[capabilities.subsystem_column].notna().sum()) if capabilities.subsystem_column else 0
    has_telemetry = len(df) > 0
    has_fault_labels = bool(capabilities.has_fault_labels or anomaly_labels)
    has_rul = bool(capabilities.rul_column or capabilities.battery_health_column)
    return {
        "datasets_loaded": len(reports),
        "source": source,
        "telemetry_rows": int(len(df)),
        "anomaly_labels": anomaly_labels,
        "subsystem_labels": subsystem_labels,
        "models": {
            "Transformer/LSTM autoencoders": {"enabled": has_telemetry, "reason": "Requires numeric telemetry sequences." if has_telemetry else "No telemetry rows found."},
            "Isolation Forest": {"enabled": has_telemetry, "reason": "Works without labels for unknown anomalies." if has_telemetry else "No telemetry rows found."},
            "Random Forest / XGBoost": {"enabled": has_fault_labels, "reason": "Requires anomaly/fault labels." if not has_fault_labels else "Labelled anomaly/fault data found."},
            "Transformer classifier": {"enabled": has_fault_labels, "reason": "Requires labelled sequence faults." if not has_fault_labels else "Labelled sequence targets available."},
            "RUL model": {"enabled": has_rul, "reason": "Requires RUL, cycle, SOH, or capacity degradation labels." if not has_rul else "Degradation labels detected."},
        },
        "warnings": [warning for report in reports for warning in getattr(report, "warnings", [])][:10],
    }
