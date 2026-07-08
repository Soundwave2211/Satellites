from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import List, Optional

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import RobustScaler


LABEL_COLUMNS = {"anomaly_label", "error_type", "subsystem_label"}


@dataclass
class PreprocessingReport:
    input_rows: int
    output_rows: int
    duplicate_rows_removed: int
    missingness_indicators_added: list[str]
    constant_columns: list[str]
    out_of_range_columns: list[str]
    warnings: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class PreparedData:
    X: np.ndarray
    feature_names: List[str]
    y_anomaly: Optional[np.ndarray]
    y_error: Optional[np.ndarray]
    y_subsystem: Optional[np.ndarray]
    numeric_frame: pd.DataFrame


def long_to_wide(
    df: pd.DataFrame,
    timestamp_col: str = "timestamp",
    channel_col: str = "channel",
    value_col: str = "value",
) -> pd.DataFrame:
    if not {timestamp_col, channel_col, value_col}.issubset(df.columns):
        return df.copy()
    wide = df.pivot_table(index=timestamp_col, columns=channel_col, values=value_col, aggfunc="mean")
    wide = wide.reset_index()
    wide.columns = [str(col) for col in wide.columns]
    return wide


def wide_to_long(df: pd.DataFrame, id_columns: list[str] | None = None) -> pd.DataFrame:
    id_columns = id_columns or [col for col in ["timestamp", "satellite_id", "source"] if col in df.columns]
    value_columns = [col for col in df.columns if col not in id_columns]
    if not value_columns:
        return df.copy()
    return df.melt(id_vars=id_columns, value_vars=value_columns, var_name="parameter_name", value_name="parameter_value")


def clean_for_training(df: pd.DataFrame) -> tuple[pd.DataFrame, PreprocessingReport]:
    cleaned = df.copy()
    input_rows = len(cleaned)
    warnings: list[str] = []
    if "timestamp" in cleaned:
        cleaned["timestamp"] = pd.to_datetime(cleaned["timestamp"], errors="coerce")
        cleaned = cleaned.sort_values("timestamp", na_position="last")
    before = len(cleaned)
    cleaned = cleaned.drop_duplicates()
    removed = before - len(cleaned)

    indicators: list[str] = []
    numeric_cols = list(cleaned.select_dtypes(include="number").columns)
    for col in numeric_cols:
        if cleaned[col].isna().any():
            indicator = f"{col}_was_missing"
            cleaned[indicator] = cleaned[col].isna().astype(int)
            indicators.append(indicator)
            cleaned[col] = cleaned[col].interpolate(limit_direction="both").fillna(cleaned[col].median())

    for col in cleaned.columns:
        if cleaned[col].dtype == "object":
            cleaned[col] = cleaned[col].fillna("unknown")

    constant_columns = [str(col) for col in numeric_cols if cleaned[col].nunique(dropna=True) <= 1]
    out_of_range_columns: list[str] = []
    for col in numeric_cols:
        series = pd.to_numeric(cleaned[col], errors="coerce")
        if series.notna().any():
            q1, q3 = series.quantile([0.25, 0.75])
            iqr = q3 - q1
            if iqr > 0 and ((series < q1 - 8 * iqr) | (series > q3 + 8 * iqr)).any():
                out_of_range_columns.append(str(col))

    if not indicators:
        warnings.append("No missingness indicators were needed.")
    if constant_columns:
        warnings.append("Constant columns were detected and preserved for traceability.")

    return cleaned, PreprocessingReport(input_rows, len(cleaned), removed, indicators, constant_columns, out_of_range_columns, warnings)


def normalise_anomaly_label(series: pd.Series) -> Optional[np.ndarray]:
    if series.isna().all():
        return None
    values = series.astype(str).str.lower().str.strip()
    positives = values.isin(["1", "true", "yes", "anomaly", "fault", "error", "failed", "failure"])
    negatives = values.isin(["0", "false", "no", "normal", "nominal", "ok"])
    if positives.sum() + negatives.sum() == 0:
        return None
    out = np.full(len(series), -1, dtype=int)
    out[positives.to_numpy()] = 1
    out[negatives.to_numpy()] = 0
    out[out == -1] = positives.to_numpy()[out == -1].astype(int)
    return out


def prepare_features(df: pd.DataFrame) -> PreparedData:
    numeric = df.drop(columns=[c for c in LABEL_COLUMNS if c in df.columns], errors="ignore").copy()
    if "timestamp" in numeric:
        ts = pd.to_datetime(numeric["timestamp"], errors="coerce")
        numeric["hour"] = ts.dt.hour.fillna(0)
        numeric["dayofyear"] = ts.dt.dayofyear.fillna(1)
        numeric = numeric.drop(columns=["timestamp"])

    for col in numeric.columns:
        if numeric[col].dtype == "object":
            numeric[col] = pd.factorize(numeric[col].astype(str))[0]
    numeric = numeric.apply(pd.to_numeric, errors="coerce")
    numeric = numeric.loc[:, numeric.notna().any(axis=0)]

    if numeric.empty:
        numeric = pd.DataFrame({"row_index": np.arange(len(df))})

    imputer = SimpleImputer(strategy="median")
    scaler = RobustScaler()
    X = scaler.fit_transform(imputer.fit_transform(numeric))
    numeric.attrs["imputer"] = imputer
    numeric.attrs["scaler"] = scaler

    y_anomaly = normalise_anomaly_label(df["anomaly_label"]) if "anomaly_label" in df else None
    y_error = None
    if "error_type" in df and not df["error_type"].isna().all():
        y_error = df["error_type"].fillna("unknown").astype(str).to_numpy()
    y_subsystem = None
    if "subsystem_label" in df and not df["subsystem_label"].isna().all():
        y_subsystem = df["subsystem_label"].fillna("Unknown subsystem").astype(str).to_numpy()

    return PreparedData(X=X, feature_names=list(numeric.columns), y_anomaly=y_anomaly, y_error=y_error, y_subsystem=y_subsystem, numeric_frame=numeric)


def transform_with_artifacts(df: pd.DataFrame, feature_names: List[str], imputer: SimpleImputer, scaler: RobustScaler) -> tuple[np.ndarray, pd.DataFrame]:
    prepared = prepare_features(df)
    numeric = prepared.numeric_frame.copy()
    for feature in feature_names:
        if feature not in numeric:
            numeric[feature] = np.nan
    numeric = numeric[feature_names]
    X = scaler.transform(imputer.transform(numeric))
    return X, numeric
