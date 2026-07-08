from __future__ import annotations

import numpy as np
import pandas as pd


def _entropy(values: np.ndarray) -> float:
    values = values[np.isfinite(values)]
    if len(values) == 0:
        return 0.0
    hist, _ = np.histogram(values, bins=min(10, max(2, len(values) // 2)), density=True)
    hist = hist[hist > 0]
    return float(-np.sum(hist * np.log(hist)))


def engineer_tabular_features(df: pd.DataFrame, window: int = 8) -> pd.DataFrame:
    """Generate compact engineered features while preserving original columns."""
    out = df.copy()
    numeric_cols = list(out.select_dtypes(include="number").columns)
    for col in numeric_cols[:40]:
        series = pd.to_numeric(out[col], errors="coerce")
        out[f"{col}_rolling_mean"] = series.rolling(window, min_periods=1).mean()
        out[f"{col}_rolling_std"] = series.rolling(window, min_periods=2).std().fillna(0)
        out[f"{col}_gradient"] = series.diff().fillna(0)
        out[f"{col}_missing_ratio"] = series.isna().rolling(window, min_periods=1).mean()
    return out


def summarise_window_features(X: np.ndarray, feature_names: list[str]) -> pd.DataFrame:
    rows = []
    for window in X:
        row: dict[str, float] = {}
        for idx, name in enumerate(feature_names):
            values = window[:, idx]
            finite = values[np.isfinite(values)]
            if len(finite) == 0:
                finite = np.array([0.0])
            row[f"{name}_mean"] = float(np.mean(finite))
            row[f"{name}_std"] = float(np.std(finite))
            row[f"{name}_var"] = float(np.var(finite))
            row[f"{name}_max"] = float(np.max(finite))
            row[f"{name}_min"] = float(np.min(finite))
            row[f"{name}_rms"] = float(np.sqrt(np.mean(finite**2)))
            row[f"{name}_trend"] = float(np.polyfit(np.arange(len(finite)), finite, 1)[0]) if len(finite) > 1 else 0.0
            row[f"{name}_fft_energy"] = float(np.sum(np.abs(np.fft.rfft(finite)) ** 2))
            row[f"{name}_autocorr"] = float(np.corrcoef(finite[:-1], finite[1:])[0, 1]) if len(finite) > 2 and np.std(finite) > 0 else 0.0
            row[f"{name}_peak_count"] = float(((finite[1:-1] > finite[:-2]) & (finite[1:-1] > finite[2:])).sum()) if len(finite) > 2 else 0.0
            row[f"{name}_zero_crossings"] = float(np.diff(np.signbit(finite)).sum())
            row[f"{name}_entropy"] = _entropy(finite)
        rows.append(row)
    return pd.DataFrame(rows)


def time_since_last_anomaly(y: np.ndarray | None, n_rows: int) -> np.ndarray:
    if y is None or len(y) == 0:
        return np.full(n_rows, -1)
    result = np.zeros(n_rows)
    last = -1
    for idx in range(n_rows):
        if idx < len(y) and y[idx] == 1:
            last = idx
        result[idx] = -1 if last < 0 else idx - last
    return result
