from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd


@dataclass
class QualityReport:
    quality_score: int
    quality_grade: str
    quality_warnings: list[str]
    row_count: int
    column_count: int
    numeric_channel_count: int
    missing_value_pct: float
    duplicate_pct: float
    timestamp_available: bool
    anomaly_labels_available: bool
    subsystem_labels_available: bool
    sampling_regular: bool
    constant_columns: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


def grade_for_score(score: int) -> str:
    if score >= 85:
        return "excellent"
    if score >= 70:
        return "good"
    if score >= 50:
        return "usable"
    if score >= 30:
        return "weak"
    return "unusable"


def generate_quality_report(df: pd.DataFrame) -> QualityReport:
    warnings: list[str] = []
    row_count = int(len(df))
    column_count = int(len(df.columns))
    if row_count == 0:
        return QualityReport(0, "unusable", ["No readable rows found."], 0, column_count, 0, 100.0, 0.0, False, False, False, False, [])

    numeric = df.select_dtypes(include="number")
    numeric_count = int(len(numeric.columns))
    missing_pct = float(df.isna().mean().mean() * 100)
    duplicate_pct = float(df.duplicated().mean() * 100)
    timestamp_available = "timestamp" in df.columns and pd.to_datetime(df["timestamp"], errors="coerce").notna().mean() > 0.5
    anomaly_labels = "anomaly_label" in df.columns and df["anomaly_label"].notna().any()
    subsystem_labels = "subsystem_label" in df.columns and df["subsystem_label"].notna().any()
    constant_columns = [str(col) for col in numeric.columns if numeric[col].nunique(dropna=True) <= 1]
    sampling_regular = False
    if timestamp_available and row_count >= 4:
        ts = pd.to_datetime(df["timestamp"], errors="coerce").dropna().sort_values()
        deltas = ts.diff().dropna().dt.total_seconds()
        sampling_regular = bool(len(deltas) > 2 and deltas.std() <= max(deltas.median(), 1) * 0.1)

    score = 20
    score += min(20, row_count // 100)
    score += min(20, numeric_count * 3)
    score += 15 if timestamp_available else 0
    score += 8 if anomaly_labels else 0
    score += 5 if subsystem_labels else 0
    score += 7 if sampling_regular else 0
    score -= int(min(20, missing_pct / 3))
    score -= int(min(15, duplicate_pct / 2))
    score -= min(10, len(constant_columns))
    score = max(0, min(100, score))

    if not timestamp_available:
        warnings.append("No reliable timestamp column was found.")
    if numeric_count < 2:
        warnings.append("Few numerical telemetry channels were found.")
    if missing_pct > 20:
        warnings.append("More than 20% of cells are missing.")
    if duplicate_pct > 5:
        warnings.append("Duplicate rows are present.")
    if not anomaly_labels:
        warnings.append("No anomaly labels found; training will rely more on unsupervised models.")
    if constant_columns:
        warnings.append(f"{len(constant_columns)} constant numerical columns detected.")

    return QualityReport(
        quality_score=score,
        quality_grade=grade_for_score(score),
        quality_warnings=warnings,
        row_count=row_count,
        column_count=column_count,
        numeric_channel_count=numeric_count,
        missing_value_pct=round(missing_pct, 3),
        duplicate_pct=round(duplicate_pct, 3),
        timestamp_available=timestamp_available,
        anomaly_labels_available=anomaly_labels,
        subsystem_labels_available=subsystem_labels,
        sampling_regular=sampling_regular,
        constant_columns=constant_columns[:50],
    )
