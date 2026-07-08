from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np

from ...data_loader import load_upload
from ...preprocessing import transform_with_artifacts
from ...telemetry_readiness import build_telemetry_readiness
from ..diagnosis.diagnosis_engine import DiagnosisEngine
from ..ensemble.ensemble_manager import EnsembleManager, ModelOutput
from ..explainability.explainer import plain_english_explanation, top_contributing_features
from ..models.windowing import create_sliding_windows, window_scores_to_rows
from ..recommendation.recommendation_engine import build_recommendations
from ..training.trainer import AITrainer


def _load_or_train(saved_dir: Path, raw_dir: Path, processed_dir: Path) -> dict:
    artifact_path = saved_dir / "ai_engine_artifacts.joblib"
    if not artifact_path.exists():
        AITrainer().train(raw_dir, saved_dir, processed_dir)
    return joblib.load(artifact_path)


def _severity_from_score(score: float, confidence: float) -> str:
    if score >= 0.85 and confidence >= 0.7:
        return "Critical"
    if score >= 0.65:
        return "High"
    if score >= 0.42:
        return "Medium"
    return "Low"


def _health_score(row_scores: np.ndarray, severity: str, confidence: float) -> tuple[int, str]:
    if len(row_scores) == 0:
        return 50, "No model scores were available."
    anomaly_fraction = float((row_scores >= 0.48).mean())
    peak = float(np.percentile(row_scores, 95))
    severity_penalty = {"Low": 8, "Medium": 20, "High": 35, "Critical": 50}.get(severity, 20)
    score = 100 - peak * 35 - anomaly_fraction * 30 - severity_penalty * confidence
    score = int(np.clip(round(score), 0, 100))
    reason = f"Health score is based on anomaly density ({anomaly_fraction:.1%}), peak risk ({peak:.2f}), severity ({severity}), and confidence ({confidence:.2f})."
    return score, reason


def predict_dataframe_upload(
    file_bytes: bytes,
    satellite_type: str,
    saved_dir: str | Path,
    raw_dir: str | Path,
    processed_dir: str | Path,
    filename: str = "upload",
) -> dict[str, Any]:
    saved_path = Path(saved_dir)
    artifacts = _load_or_train(saved_path, Path(raw_dir), Path(processed_dir))
    metadata = artifacts.get("metadata", {})
    mapped, schema_report, file_detection = load_upload(file_bytes, filename)
    X, numeric = transform_with_artifacts(mapped, artifacts["feature_names"], artifacts["imputer"], artifacts["scaler"])
    window_length = int(metadata.get("window_length", 16))
    stride = int(metadata.get("stride", 1))
    sequences = create_sliding_windows(X, window_length, stride)

    rf_scores = artifacts["random_forest"].predict_proba(X)
    xgb_scores = artifacts["xgboost"].predict_proba(X)
    iso_scores = artifacts["isolation_forest"].anomaly_score(X)
    transformer_scores = window_scores_to_rows(artifacts["transformer_autoencoder"].reconstruction_scores(sequences), len(X), window_length, stride)
    lstm_scores = window_scores_to_rows(artifacts["lstm_autoencoder"].reconstruction_scores(sequences), len(X), window_length, stride)
    classifier_guess, classifier_confidence = artifacts["sequence_classifier"].predict(sequences)

    outputs = [
        ModelOutput("random_forest", rf_scores, float(np.max(rf_scores)) if len(rf_scores) else 0.0, {}),
        ModelOutput("xgboost", xgb_scores, float(np.max(xgb_scores)) if len(xgb_scores) else 0.0, {}),
        ModelOutput("isolation_forest", iso_scores, float(np.max(iso_scores)) if len(iso_scores) else 0.0, {}),
        ModelOutput("transformer_autoencoder", transformer_scores, float(np.max(transformer_scores)) if len(transformer_scores) else 0.0, {}),
        ModelOutput("lstm_autoencoder", lstm_scores, float(np.max(lstm_scores)) if len(lstm_scores) else 0.0, {}),
        ModelOutput("transformer_classifier", np.full(len(X), classifier_confidence), classifier_confidence, {"guess": classifier_guess}),
    ]
    decision = EnsembleManager().combine(outputs)
    evidence = top_contributing_features(numeric, decision.row_scores)
    diagnosis = DiagnosisEngine().diagnose(
        evidence,
        decision.confidence,
        classifier_guess if classifier_confidence > 0.55 else None,
        metadata.get("supported_fault_classes", []),
    )
    if not decision.error_detected:
        diagnosis.likely_fault = "No clear anomaly detected"
        diagnosis.affected_subsystem = "Unknown subsystem"
        diagnosis.severity = "Low"
    if decision.uncertainty == "high" and decision.error_detected:
        diagnosis.likely_fault = "Diagnosis uncertain"
        diagnosis.affected_subsystem = "Unknown subsystem"

    recommendations = build_recommendations(diagnosis.likely_fault, diagnosis.affected_subsystem, decision.uncertainty)
    rul = artifacts["rul_model"].predict(X, decision.row_scores, decision.confidence)
    severity = _severity_from_score(decision.overall_score, decision.confidence) if decision.error_detected else "Low"
    if diagnosis.severity != "Low":
        severity = diagnosis.severity
    health, health_reason = _health_score(decision.row_scores, severity, decision.confidence)

    n = min(len(mapped), len(decision.row_scores))
    row_df = mapped.iloc[:n].copy()
    row_df["row_index"] = np.arange(n)
    row_df["anomaly_score"] = decision.row_scores[:n]
    error_rows_df = row_df[row_df["anomaly_score"] >= 0.48].sort_values("anomaly_score", ascending=False)
    table_cols = list(dict.fromkeys(["timestamp", "row_index", "satellite_id", "anomaly_score"] + [c for c in artifacts["feature_names"][:10] if c in row_df.columns]))
    error_rows = error_rows_df.loc[:, ~error_rows_df.columns.duplicated()][[c for c in table_cols if c in error_rows_df.columns]].head(50).to_dict(orient="records")
    readiness = build_telemetry_readiness(schema_report, list(mapped.columns))
    explanation = plain_english_explanation(diagnosis.likely_fault, evidence, decision.uncertainty)
    enriched_error_rows = []
    evidence_columns = [item.get("feature") for item in evidence[:6]]
    failure_time = rul.estimate if rul.enabled and "Estimated" in str(rul.estimate) else "Insufficient evidence to estimate time till serious failure."
    for raw_row in error_rows:
        row_index = int(raw_row.get("row_index", raw_row.get("index", 0)) or 0)
        enriched_error_rows.append(
            {
                **raw_row,
                "row_number": row_index + 1,
                "affected_subsystem": diagnosis.affected_subsystem if decision.confidence >= 0.45 else "Unknown subsystem",
                "likely_fault": diagnosis.likely_fault if decision.confidence >= 0.45 and diagnosis.likely_fault != "No clear anomaly detected" else "Diagnosis uncertain",
                "severity": severity,
                "confidence": min(round(float(decision.confidence * 100), 2), 99.0),
                "evidence_columns": evidence_columns,
                "plain_english_explanation": explanation,
                "possible_causes": recommendations["possible_causes"],
                "recommended_checks_actions": recommendations["immediate_checks"] + recommendations["engineering_actions"],
                "time_till_serious_failure": failure_time,
            }
        )

    result = {
        "product": "SatLog Doctor",
        "model_version": metadata.get("version"),
        "satellite_type": satellite_type,
        "overall_health_score": health,
        "health_score_reason": health_reason,
        "mission_health_summary": (
            "Telemetry appears normal within the limits of available channels."
            if not decision.error_detected
            else f"{diagnosis.likely_fault} affecting {diagnosis.affected_subsystem}; severity {severity} with {decision.uncertainty} uncertainty."
        ),
        "channels_checked": readiness["usable_telemetry_columns"],
        "channels_not_checked": readiness["missing_important_columns"],
        "error_rows": enriched_error_rows,
        "anomalous_rows": enriched_error_rows,
        "only_error_rows_count": int(len(error_rows_df)),
        "detected_faults": [diagnosis.likely_fault] if decision.error_detected else [],
        "detected_errors": [diagnosis.likely_fault] if decision.error_detected else [],
        "affected_subsystems": [diagnosis.affected_subsystem] if decision.error_detected else [],
        "affected_subsystem": diagnosis.affected_subsystem,
        "affected_part": diagnosis.affected_subsystem,
        "likely_error_type": diagnosis.likely_fault,
        "severity": severity,
        "confidence": min(round(float(decision.confidence * 100), 2), 99.0),
        "uncertainty": decision.uncertainty,
        "reason": diagnosis.reason,
        "evidence": diagnosis.reason,
        "supporting_evidence": diagnosis.supporting_evidence,
        "feature_evidence": evidence,
        "explanation": explanation,
        "recommendations": recommendations,
        "recommended_checks": recommendations["immediate_checks"],
        "possible_causes": recommendations["possible_causes"],
        "recommended_corrective_actions": recommendations["engineering_actions"],
        "priority": recommendations["priority"],
        "risk_level": rul.risk_trend,
        "rul": {
            "enabled": rul.enabled,
            "estimate": rul.estimate,
            "risk_trend": rul.risk_trend,
            "reason": rul.reason,
            "predicted_value": rul.predicted_value,
        },
        "time_until_serious_failure": {
            "estimate": rul.estimate,
            "supported": rul.enabled and "Estimated" in rul.estimate,
            "reason": rul.reason,
        },
        "model_outputs": decision.model_outputs,
        "error_detected": bool(decision.error_detected),
        "timeline": [
            {"index": int(i), "timestamp": str(row_df.iloc[i].get("timestamp", i)), "score": float(decision.row_scores[i])}
            for i in range(n)
        ],
        "file_detection": {
            "filename": file_detection.filename,
            "kind": file_detection.kind.value,
            "source": file_detection.source.value,
            "data_type": file_detection.data_type.value,
            "confidence": file_detection.confidence,
            "notes": file_detection.notes,
        },
        "schema_mapping": schema_report.__dict__,
        "telemetry_readiness": readiness,
        "model_notes": {
            "classifier_guess": classifier_guess,
            "classifier_confidence": round(classifier_confidence * 100, 2),
            "label_mode": metadata.get("label_mode", "unknown"),
            "low_confidence_policy": "Predictions below confidence thresholds are returned as Diagnosis uncertain.",
        },
    }
    return result
