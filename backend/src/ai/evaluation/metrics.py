from __future__ import annotations

import numpy as np
import warnings
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def classification_report_dict(y_true: np.ndarray, y_pred: np.ndarray, y_score: np.ndarray | None = None) -> dict:
    report = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist(),
        "false_negative_rate": float(((y_true == 1) & (y_pred == 0)).sum() / max((y_true == 1).sum(), 1)),
    }
    if y_score is not None and len(np.unique(y_true)) > 1:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            report["roc_auc"] = float(roc_auc_score(y_true, y_score))
            report["pr_auc"] = float(average_precision_score(y_true, y_score))
            report["brier_score"] = float(brier_score_loss(y_true, np.clip(y_score, 0, 1)))
            frac_pos, mean_pred = calibration_curve(y_true, np.clip(y_score, 0, 1), n_bins=min(8, max(2, len(y_true) // 10)))
            report["calibration"] = {"mean_predicted": mean_pred.tolist(), "fraction_positive": frac_pos.tolist()}
    else:
        report["roc_auc"] = None
        report["pr_auc"] = None
        report["brier_score"] = None
        report["calibration"] = {"mean_predicted": [], "fraction_positive": []}
    return report
