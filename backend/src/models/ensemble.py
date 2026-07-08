from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class EnsembleOutput:
    row_scores: np.ndarray
    overall_score: float
    confidence: float
    uncertainty: str
    error_detected: bool


def _normalise(scores: np.ndarray) -> np.ndarray:
    if len(scores) == 0:
        return scores
    lo, hi = np.percentile(scores, [5, 95])
    return np.clip((scores - lo) / max(hi - lo, 1e-9), 0, 1)


class EnsembleScorer:
    def combine(self, score_sets: list[np.ndarray]) -> EnsembleOutput:
        usable = [s for s in score_sets if s is not None and len(s) > 0]
        if not usable:
            return EnsembleOutput(np.array([]), 0.0, 0.0, "high", False)
        min_len = min(len(s) for s in usable)
        matrix = np.vstack([_normalise(s[:min_len]) for s in usable])
        row_scores = np.average(matrix, axis=0)
        overall = float(np.percentile(row_scores, 95))
        agreement = float(1.0 - np.mean(np.std(matrix, axis=0)))
        confidence = float(np.clip((overall * 0.75 + agreement * 0.25), 0, 1))
        uncertainty = "low" if confidence >= 0.78 else "medium" if confidence >= 0.55 else "high"
        return EnsembleOutput(row_scores=row_scores, overall_score=overall, confidence=confidence, uncertainty=uncertainty, error_detected=overall >= 0.48)
