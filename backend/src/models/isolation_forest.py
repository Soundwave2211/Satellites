from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest

from backend.src.core.config_loader import model_defaults


class IsolationForestModel:
    def __init__(self) -> None:
        params = model_defaults().get("tabular", {}).get("isolation_forest", {})
        self.model = IsolationForest(n_estimators=220, contamination=params.get("contamination", "auto"), random_state=42, n_jobs=-1)
        self.is_trained = False
        self.threshold = 0.6

    def fit(self, X: np.ndarray) -> dict:
        self.model.fit(X)
        raw = -self.model.score_samples(X)
        lo, hi = np.percentile(raw, [5, 95])
        scores = (raw - lo) / max(hi - lo, 1e-9)
        self.threshold = float(np.percentile(scores, 90))
        self.is_trained = True
        return {"trained": True, "threshold": self.threshold}

    def anomaly_score(self, X: np.ndarray) -> np.ndarray:
        raw = -self.model.score_samples(X)
        lo, hi = np.percentile(raw, [5, 95])
        return np.clip((raw - lo) / max(hi - lo, 1e-9), 0, 1)
