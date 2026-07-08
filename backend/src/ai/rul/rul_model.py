from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split


@dataclass
class RULResult:
    enabled: bool
    estimate: str
    risk_trend: str
    reason: str
    predicted_value: float | None = None


class RULModel:
    def __init__(self) -> None:
        self.model = RandomForestRegressor(n_estimators=120, random_state=42, min_samples_leaf=2, n_jobs=-1)
        self.is_trained = False
        self.metrics: dict = {}

    def fit(self, X: np.ndarray, y: np.ndarray | None) -> dict:
        if y is None or len(y) < 20 or np.nanstd(y) == 0:
            return {"trained": False, "reason": "No reliable RUL labels were available."}
        mask = np.isfinite(y)
        if mask.sum() < 20:
            return {"trained": False, "reason": "Too few finite RUL labels were available."}
        X_use, y_use = X[mask], y[mask]
        X_train, X_test, y_train, y_test = train_test_split(X_use, y_use, test_size=0.25, random_state=42)
        self.model.fit(X_train, y_train)
        pred = self.model.predict(X_test)
        self.is_trained = True
        self.metrics = {
            "trained": True,
            "mae": float(mean_absolute_error(y_test, pred)),
            "r2": float(r2_score(y_test, pred)) if len(y_test) > 1 else None,
        }
        return self.metrics

    def predict(self, X: np.ndarray, anomaly_scores: np.ndarray, confidence: float) -> RULResult:
        if self.is_trained:
            pred = float(np.median(self.model.predict(X[-min(len(X), 128) :])))
            if confidence < 0.55:
                return RULResult(True, "Cannot estimate remaining useful life from available telemetry.", "Medium", "RUL model exists, but confidence is too low.", pred)
            return RULResult(True, f"Estimated remaining useful life: {pred:.1f} labelled units.", _risk_trend(anomaly_scores), "RUL labels were available during training.", pred)
        return RULResult(False, "Cannot estimate remaining useful life from available telemetry.", _risk_trend(anomaly_scores), "No supported RUL labels were found during training.", None)


def _risk_trend(scores: np.ndarray) -> str:
    if len(scores) < 4:
        return "Insufficient evidence"
    recent = float(np.percentile(scores[-min(20, len(scores)) :], 90))
    slope = float(np.polyfit(np.arange(len(scores)), scores, 1)[0]) if len(scores) > 2 else 0.0
    if recent >= 0.82 or slope > 0.01:
        return "Critical"
    if recent >= 0.65 or slope > 0.005:
        return "High"
    if recent >= 0.45 or slope > 0.001:
        return "Medium"
    return "Low"
