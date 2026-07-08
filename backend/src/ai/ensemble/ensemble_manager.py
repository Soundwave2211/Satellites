from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ...core.config_loader import model_defaults


DEFAULT_WEIGHTS = {
    "transformer_autoencoder": 0.24,
    "lstm_autoencoder": 0.18,
    "isolation_forest": 0.22,
    "random_forest": 0.18,
    "xgboost": 0.12,
    "transformer_classifier": 0.06,
}


@dataclass
class ModelOutput:
    name: str
    row_scores: np.ndarray
    confidence: float
    metadata: dict


@dataclass
class EnsembleDecision:
    row_scores: np.ndarray
    overall_score: float
    error_detected: bool
    confidence: float
    uncertainty: str
    reason: str
    model_outputs: dict


def _normalise(scores: np.ndarray) -> np.ndarray:
    if len(scores) == 0:
        return scores
    lo, hi = np.percentile(scores, [5, 95])
    return np.clip((scores - lo) / max(hi - lo, 1e-9), 0, 1)


class EnsembleManager:
    def __init__(self, weights: dict[str, float] | None = None, threshold: float = 0.48, strategy: str | None = None) -> None:
        self.weights = weights or DEFAULT_WEIGHTS
        self.threshold = threshold
        defaults = model_defaults().get("ensemble", {})
        self.strategy = strategy or defaults.get("default_strategy", "weighted_average")

    @staticmethod
    def choose_strategy(validation_metrics: dict) -> str:
        candidates = validation_metrics.get("ensemble_strategies", {}) if isinstance(validation_metrics, dict) else {}
        if not candidates:
            return "weighted_average"
        def score(item: tuple[str, dict]) -> float:
            metrics = item[1] or {}
            return float(metrics.get("recall", 0.0)) * 0.55 + float(metrics.get("f1", 0.0)) * 0.3 + float(metrics.get("roc_auc", 0.0)) * 0.15
        return max(candidates.items(), key=score)[0]

    def _combine_scores(self, usable: list[ModelOutput], n: int) -> tuple[np.ndarray, dict]:
        matrices = [_normalise(output.row_scores[:n]) for output in usable]
        model_outputs = {}
        for output, scores in zip(usable, matrices):
            model_outputs[output.name] = {
                "confidence": output.confidence,
                "max_score": float(np.max(scores)) if len(scores) else 0.0,
                **output.metadata,
            }
        if self.strategy == "majority_voting":
            votes = [(scores >= self.threshold).astype(float) for scores in matrices]
            return np.mean(votes, axis=0), model_outputs
        if self.strategy == "soft_voting":
            confidences = np.array([max(output.confidence, 0.05) for output in usable], dtype=float)
            confidences = confidences / max(float(confidences.sum()), 1e-9)
            return np.sum([scores * weight for scores, weight in zip(matrices, confidences)], axis=0), model_outputs
        weighted = []
        total_weight = 0.0
        for output, scores in zip(usable, matrices):
            weight = float(self.weights.get(output.name, 0.1))
            weighted.append(scores * weight)
            total_weight += weight
        return np.sum(weighted, axis=0) / max(total_weight, 1e-9), model_outputs

    def combine(self, outputs: list[ModelOutput]) -> EnsembleDecision:
        usable = [output for output in outputs if len(output.row_scores) > 0]
        if not usable:
            return EnsembleDecision(np.array([]), 0.0, False, 0.0, "high", "No model outputs were available.", {})
        n = min(len(output.row_scores) for output in usable)
        row_scores, model_outputs = self._combine_scores(usable, n)
        overall = float(np.percentile(row_scores, 95))
        matrix = np.vstack([_normalise(output.row_scores[:n]) for output in usable])
        agreement = float(1.0 - np.mean(np.std(matrix, axis=0)))
        confidence = float(np.clip(overall * 0.6 + agreement * 0.3 + min(len(usable), 6) / 60, 0, 0.99))
        uncertainty = "low" if confidence >= 0.78 else "medium" if confidence >= 0.55 else "high"
        error_detected = overall >= self.threshold
        reason = f"{self.strategy.replace('_', ' ').title()} ensemble crossed the anomaly threshold." if error_detected else f"{self.strategy.replace('_', ' ').title()} ensemble did not cross the anomaly threshold."
        if uncertainty == "high":
            reason += " Model confidence is low; diagnosis must remain cautious."
        return EnsembleDecision(row_scores, overall, error_detected, confidence, uncertainty, reason, model_outputs)
