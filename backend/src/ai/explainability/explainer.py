from __future__ import annotations

import numpy as np
import pandas as pd


def top_contributing_features(numeric_frame: pd.DataFrame, row_scores: np.ndarray, top_n: int = 8) -> list[dict]:
    if numeric_frame.empty or len(row_scores) == 0:
        return []
    n = min(len(numeric_frame), len(row_scores))
    top_rows = np.argsort(row_scores[:n])[-max(3, min(25, n)) :]
    baseline = numeric_frame.mean(numeric_only=True)
    spread = numeric_frame.std(numeric_only=True).replace(0, 1)
    z = ((numeric_frame.iloc[top_rows] - baseline) / spread).abs().mean().sort_values(ascending=False)
    evidence = []
    for feature, value in z.head(top_n).items():
        observed = numeric_frame.iloc[top_rows][feature].mean()
        direction = "high" if observed > baseline[feature] else "low"
        evidence.append({"feature": str(feature), "direction": direction, "importance": float(min(value / 5, 1.0))})
    return evidence


def plain_english_explanation(likely_fault: str, feature_evidence: list[dict], uncertainty: str) -> str:
    if likely_fault == "Diagnosis uncertain":
        return "The AI found unusual telemetry, but it is not sufficiently confident to name a specific fault."
    if not feature_evidence:
        return "The AI detected an anomaly, but no reliable feature-level explanation was available."
    readable = [str(item["feature"]).replace("_", " ") for item in feature_evidence[:3]]
    joined = ", ".join(readable)
    return f"The diagnosis was mainly influenced by {joined}. These variables behaved differently from the training baseline. Uncertainty is {uncertainty}."

