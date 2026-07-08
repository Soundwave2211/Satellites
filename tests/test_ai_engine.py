from __future__ import annotations

from pathlib import Path

import numpy as np

from backend.src.ai.diagnosis.diagnosis_engine import DiagnosisEngine
from backend.src.ai.ensemble.ensemble_manager import EnsembleManager, ModelOutput
from backend.src.ai.inference.predict import predict_dataframe_upload
from backend.src.ai.recommendation.recommendation_engine import build_recommendations
from backend.src.ai.rul.rul_model import RULModel
from backend.src.ai.training.trainer import AITrainer


def test_ensemble_combines_multiple_models() -> None:
    outputs = [
        ModelOutput("random_forest", np.array([0.1, 0.8, 0.9]), 0.9, {}),
        ModelOutput("isolation_forest", np.array([0.0, 0.7, 1.0]), 0.8, {}),
    ]
    decision = EnsembleManager(threshold=0.4).combine(outputs)
    assert decision.error_detected
    assert decision.confidence < 1.0
    assert "random_forest" in decision.model_outputs


def test_diagnosis_returns_uncertain_when_confidence_low() -> None:
    result = DiagnosisEngine().diagnose([{"feature": "battery_voltage", "direction": "low"}], 0.2, None, [])
    assert result.likely_fault == "Diagnosis uncertain"
    assert result.affected_subsystem == "Unknown subsystem"


def test_recommendation_unknown_anomaly_is_review_first() -> None:
    recs = build_recommendations("Diagnosis uncertain", "Unknown subsystem", "high")
    assert recs["priority"] == "Engineering review"


def test_rul_without_labels_returns_insufficient_evidence() -> None:
    model = RULModel()
    assert model.fit(np.ones((10, 3)), None)["trained"] is False
    result = model.predict(np.ones((5, 3)), np.array([0.1, 0.2, 0.3, 0.2, 0.3]), 0.8)
    assert result.enabled is False
    assert "Cannot estimate" in result.estimate


def test_ai_train_and_predict_sample(tmp_path: Path) -> None:
    saved_dir = tmp_path / "models"
    report = AITrainer(window_length=8).train("data/sample_uploads", saved_dir, tmp_path / "processed")
    assert report["version"] == "ai-engine-v1"
    assert (saved_dir / "ai_engine_artifacts.joblib").exists()
    payload = Path("data/sample_uploads/synthetic_satellite_datalog.csv").read_bytes()
    result = predict_dataframe_upload(payload, "CubeSat", saved_dir, "data/sample_uploads", tmp_path / "processed", "synthetic_satellite_datalog.csv")
    assert "model_outputs" in result
    assert "rul" in result
    assert result["confidence"] < 100
