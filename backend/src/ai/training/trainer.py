from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from ...data_loader import load_processed_datasets, load_raw_datasets
from ...core.config_loader import model_defaults
from ...models.isolation_forest import IsolationForestModel
from ...models.lstm_autoencoder import LSTMAutoencoder
from ...models.tabular_baseline import TabularBaseline
from ...models.transformer_autoencoder import TransformerAutoencoder
from ...models.transformer_classifier import TransformerSequenceClassifier
from ...preprocessing import prepare_features
from ..evaluation.metrics import classification_report_dict
from ..models.windowing import create_sliding_windows
from ..models.xgboost_classifier import XGBoostFaultClassifier
from ..rul.rul_model import RULModel
from .dataset_detection import detect_dataset_capabilities


MODEL_VERSION = "ai-engine-v1"


def _pseudo_labels(X: np.ndarray) -> np.ndarray:
    y = np.zeros(len(X), dtype=int)
    y[np.argsort(np.linalg.norm(X, axis=1))[-max(1, int(len(X) * 0.08)) :]] = 1
    return y


def _rul_target(df, capabilities) -> np.ndarray | None:
    if capabilities.rul_column and capabilities.rul_column in df:
        return np.asarray(df[capabilities.rul_column], dtype=float)
    if capabilities.battery_health_column and "cycle" in df.columns:
        capacity = np.asarray(df[capabilities.battery_health_column], dtype=float)
        if np.isfinite(capacity).sum() >= 20 and np.nanmax(capacity) > np.nanmin(capacity):
            threshold = np.nanmax(capacity) * 0.8
            below = np.where(capacity <= threshold)[0]
            if len(below):
                failure_idx = below[0]
                return np.maximum(failure_idx - np.arange(len(df)), 0).astype(float)
    return None


class AITrainer:
    def __init__(self, window_length: int | None = None, stride: int | None = None, prediction_horizon: int | None = None) -> None:
        defaults = model_defaults().get("training", {})
        self.window_length = int(window_length or defaults.get("window_length", 24))
        self.stride = int(stride or defaults.get("stride", 1))
        self.prediction_horizon = int(prediction_horizon or defaults.get("prediction_horizon", 1))
        self.epochs = int(defaults.get("epochs", 8))
        self.max_sequence_rows = int(defaults.get("max_sequence_rows", 6000))

    def train(self, raw_dir: str | Path, saved_dir: str | Path, processed_dir: str | Path | None = None) -> dict[str, Any]:
        saved_path = Path(saved_dir)
        saved_path.mkdir(parents=True, exist_ok=True)
        df, reports = load_processed_datasets(processed_dir or "backend/data/processed")
        training_source = str(processed_dir or "backend/data/processed")
        if df.empty:
            df, reports = load_raw_datasets(raw_dir)
            training_source = str(raw_dir)
        if df.empty:
            sample_path = Path(raw_dir).parent / "sample_uploads" / "synthetic_satellite_datalog.csv"
            df, reports = load_raw_datasets(sample_path.parent)
            training_source = str(sample_path.parent)
        if df.empty:
            raise ValueError("No readable datasets found for AI engine training.")

        if processed_dir:
            Path(processed_dir).mkdir(parents=True, exist_ok=True)
            df.to_csv(Path(processed_dir) / "standardised_training_data.csv", index=False)

        capabilities = detect_dataset_capabilities(df)
        prepared = prepare_features(df)
        X = prepared.X
        y_anomaly = prepared.y_anomaly
        label_mode = "ground_truth_or_dataset_labels" if y_anomaly is not None else "pseudo_labels_from_unsupervised_outliers"
        if y_anomaly is None:
            y_anomaly = _pseudo_labels(X)

        tabular = TabularBaseline()
        rf_metrics = tabular.fit(X, y_anomaly)
        rf_scores = tabular.predict_proba(X)

        xgb = XGBoostFaultClassifier()
        xgb_metrics = xgb.fit(X, y_anomaly)
        xgb_scores = xgb.predict_proba(X)

        iso = IsolationForestModel()
        iso_metrics = iso.fit(X)

        sequence_X = X[: min(len(X), self.max_sequence_rows)]
        sequence_labels = (
            prepared.y_error[: len(sequence_X)]
            if prepared.y_error is not None and capabilities.has_fault_labels
            else y_anomaly[: len(sequence_X)].astype(str)
        )
        sequences = create_sliding_windows(sequence_X, self.window_length, self.stride)

        sequence_epochs = max(2, min(self.epochs, 12))
        transformer_auto = TransformerAutoencoder(epochs=sequence_epochs)
        transformer_metrics = transformer_auto.fit(sequences)
        lstm_auto = LSTMAutoencoder(epochs=sequence_epochs)
        lstm_metrics = lstm_auto.fit(sequences)
        sequence_classifier = TransformerSequenceClassifier(epochs=sequence_epochs)
        sequence_metrics = sequence_classifier.fit(sequences, sequence_labels)

        rul = RULModel()
        rul_metrics = rul.fit(X, _rul_target(df, capabilities))

        rf_pred = (rf_scores >= 0.5).astype(int)
        evaluation = {
            "random_forest": classification_report_dict(y_anomaly, rf_pred, rf_scores),
            "xgboost": classification_report_dict(y_anomaly, (xgb_scores >= 0.5).astype(int), xgb_scores),
        }

        supported_fault_classes = sorted(set(prepared.y_error.astype(str))) if prepared.y_error is not None and capabilities.has_fault_labels else []
        metadata = {
            "version": MODEL_VERSION,
            "training_date": datetime.now(timezone.utc).isoformat(),
            "datasets_used": training_source,
            "rows": int(len(df)),
            "features": prepared.feature_names,
            "window_length": self.window_length,
            "stride": self.stride,
            "prediction_horizon": self.prediction_horizon,
            "capabilities": capabilities.to_dict(),
            "label_mode": label_mode,
            "supported_fault_classes": supported_fault_classes,
        }
        artifacts = {
            "metadata": metadata,
            "feature_names": prepared.feature_names,
            "imputer": prepared.numeric_frame.attrs["imputer"],
            "scaler": prepared.numeric_frame.attrs["scaler"],
            "random_forest": tabular,
            "xgboost": xgb,
            "isolation_forest": iso,
            "transformer_autoencoder": transformer_auto,
            "lstm_autoencoder": lstm_auto,
            "sequence_classifier": sequence_classifier,
            "rul_model": rul,
        }
        joblib.dump(artifacts, saved_path / "ai_engine_artifacts.joblib")
        joblib.dump(artifacts, saved_path / "ensemble_artifacts.joblib")
        training_report = {
            **metadata,
            "metrics": {
                "random_forest": rf_metrics,
                "xgboost": xgb_metrics,
                "isolation_forest": iso_metrics,
                "transformer_autoencoder": transformer_metrics,
                "lstm_autoencoder": lstm_metrics,
                "transformer_classifier": sequence_metrics,
                "rul": rul_metrics,
            },
            "evaluation": evaluation,
            "schema_reports": [r.__dict__ for r in reports[:8]],
            "training_curves": {
                "transformer_autoencoder_loss": transformer_metrics.get("loss"),
                "lstm_autoencoder_loss": lstm_metrics.get("loss"),
                "transformer_classifier_loss": sequence_metrics.get("loss"),
            },
        }
        joblib.dump(training_report, saved_path / "training_metrics.joblib")
        return training_report
