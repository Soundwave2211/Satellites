from __future__ import annotations

import numpy as np


def health_score(row_scores: np.ndarray, confidence: float) -> int:
    if len(row_scores) == 0:
        return 50
    risk = float(np.percentile(row_scores, 95))
    score = 100 - (risk * 70 + (1 - confidence) * 15)
    return int(np.clip(round(score), 0, 100))


def estimate_time_to_failure(row_scores: np.ndarray, timestamps: list[str], confidence: float) -> dict:
    if len(row_scores) < 12 or confidence < 0.65:
        return {
            "estimate": "Insufficient evidence.",
            "supported": False,
            "reason": "The upload is too short, too uncertain, or does not show a reliable worsening trend.",
        }
    x = np.arange(len(row_scores))
    slope = float(np.polyfit(x, row_scores, 1)[0])
    current = float(row_scores[-1])
    if slope <= 0.002 or current < 0.45:
        return {
            "estimate": "Insufficient evidence.",
            "supported": False,
            "reason": "Anomaly scores are not rising fast enough to support a serious-failure forecast.",
        }
    steps = max(int((0.85 - current) / slope), 1)
    return {
        "estimate": f"Approximately {steps} telemetry rows until serious risk threshold, if the current trend continues.",
        "supported": True,
        "reason": "Recent anomaly scores show a positive trend with sufficient model confidence.",
    }
