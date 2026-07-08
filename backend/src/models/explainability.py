from __future__ import annotations

from typing import List

import numpy as np
import pandas as pd


def top_feature_evidence(numeric_frame: pd.DataFrame, row_scores: np.ndarray, feature_names: List[str], top_n: int = 6) -> list[dict]:
    if numeric_frame.empty or len(row_scores) == 0:
        return []
    n = min(len(numeric_frame), len(row_scores))
    top_rows = np.argsort(row_scores[:n])[-max(3, min(20, n)) :]
    subset = numeric_frame.iloc[top_rows]
    z = (subset - numeric_frame.mean(numeric_only=True)) / numeric_frame.std(numeric_only=True).replace(0, 1)
    magnitudes = z.abs().mean().sort_values(ascending=False)
    evidence = []
    for name, score in magnitudes.head(top_n).items():
        direction = "high" if subset[name].mean() > numeric_frame[name].mean() else "low"
        evidence.append({"feature": str(name), "direction": direction, "importance": float(min(abs(score), 5) / 5)})
    return evidence


def shap_summary(model, X: np.ndarray, feature_names: List[str]) -> list[dict]:
    try:
        import shap

        sample = X[: min(len(X), 300)]
        explainer = shap.TreeExplainer(model)
        values = explainer.shap_values(sample)
        if isinstance(values, list):
            values = values[-1]
        magnitudes = np.abs(values).mean(axis=0)
        idx = np.argsort(magnitudes)[::-1][:6]
        return [{"feature": feature_names[i], "importance": float(magnitudes[i])} for i in idx]
    except Exception:
        return []

