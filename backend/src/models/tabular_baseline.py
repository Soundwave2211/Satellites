from __future__ import annotations

import numpy as np
import warnings
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.calibration import CalibratedClassifierCV

from backend.src.core.config_loader import model_defaults


class TabularBaseline:
    def __init__(self) -> None:
        params = model_defaults().get("tabular", {}).get("random_forest", {})
        self.model = RandomForestClassifier(
            n_estimators=int(params.get("n_estimators", 350)),
            class_weight=params.get("class_weight", "balanced"),
            random_state=42,
            max_depth=params.get("max_depth"),
            min_samples_leaf=int(params.get("min_samples_leaf", 2)),
            n_jobs=-1,
        )
        self.calibrator = None
        self.is_trained = False

    def fit(self, X: np.ndarray, y: np.ndarray) -> dict:
        classes = np.unique(y)
        if len(classes) < 2:
            return {"trained": False, "reason": "Only one anomaly class was available."}
        stratify = y if min(np.bincount(y.astype(int))) >= 2 else None
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=stratify)
        self.model.fit(X_train, y_train)
        calibration_method = "none"
        if min(np.bincount(y_train.astype(int))) >= 3:
            method = "isotonic" if min(np.bincount(y_train.astype(int))) >= 20 else "sigmoid"
            self.calibrator = CalibratedClassifierCV(self.model, method=method, cv=3)
            self.calibrator.fit(X_train, y_train)
            calibration_method = method
        self.is_trained = True
        pred = self.model.predict(X_test)
        proba = self.predict_proba(X_test)
        metrics = {
            "trained": True,
            "calibration": calibration_method,
            "accuracy": float(accuracy_score(y_test, pred)),
            "precision": float(precision_score(y_test, pred, zero_division=0)),
            "recall": float(recall_score(y_test, pred, zero_division=0)),
            "f1": float(f1_score(y_test, pred, zero_division=0)),
            "false_negative_rate": float(((y_test == 1) & (pred == 0)).sum() / max((y_test == 1).sum(), 1)),
            "confusion_matrix": confusion_matrix(y_test, pred, labels=[0, 1]).tolist(),
        }
        try:
            if len(np.unique(y_test)) < 2:
                metrics["auroc"] = None
            else:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    metrics["auroc"] = float(roc_auc_score(y_test, proba))
        except Exception:
            metrics["auroc"] = None
        return metrics

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        if not self.is_trained:
            return np.full(len(X), 0.5)
        estimator = self.calibrator or self.model
        return estimator.predict_proba(X)[:, 1]
