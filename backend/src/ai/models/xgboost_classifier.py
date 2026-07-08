from __future__ import annotations

import numpy as np
from sklearn.calibration import CalibratedClassifierCV

from ...core.config_loader import model_defaults


class XGBoostFaultClassifier:
    def __init__(self) -> None:
        self.model = None
        self.calibrator = None
        self.is_trained = False
        self.reason = ""

    def fit(self, X: np.ndarray, y: np.ndarray) -> dict:
        if y is None or len(np.unique(y)) < 2:
            self.reason = "Fault classifier skipped because fewer than two classes were available."
            return {"trained": False, "reason": self.reason}
        try:
            from xgboost import XGBClassifier

            params = model_defaults().get("tabular", {}).get("xgboost", {})
            self.model = XGBClassifier(
                n_estimators=int(params.get("n_estimators", 350)),
                max_depth=int(params.get("max_depth", 4)),
                learning_rate=float(params.get("learning_rate", 0.05)),
                subsample=float(params.get("subsample", 0.9)),
                colsample_bytree=float(params.get("colsample_bytree", 0.9)),
                objective="binary:logistic" if len(np.unique(y)) == 2 else "multi:softprob",
                eval_metric=params.get("eval_metric", "logloss"),
                random_state=42,
            )
            self.model.fit(X, y)
            counts = np.bincount(y.astype(int)) if np.issubdtype(y.dtype, np.integer) else np.array([])
            calibration = "none"
            if len(counts) >= 2 and counts.min() >= 3:
                calibration = "isotonic" if counts.min() >= 20 else "sigmoid"
                self.calibrator = CalibratedClassifierCV(self.model, method=calibration, cv=3)
                self.calibrator.fit(X, y)
            self.is_trained = True
            return {"trained": True, "classes": [str(v) for v in np.unique(y)], "calibration": calibration}
        except Exception as exc:
            self.reason = str(exc)
            return {"trained": False, "reason": self.reason}

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        if not self.is_trained or self.model is None:
            return np.full(len(X), 0.5)
        estimator = self.calibrator or self.model
        proba = estimator.predict_proba(X)
        if proba.ndim == 2:
            return proba[:, -1]
        return np.asarray(proba)
