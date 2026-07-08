from __future__ import annotations

from dataclasses import asdict, dataclass

from ...core.rule_engine import match_subsystem_rule


FAULT_CLASSES = {
    "Battery anomaly",
    "Power anomaly",
    "Solar anomaly",
    "Communication anomaly",
    "ADCS anomaly",
    "Thermal anomaly",
    "Payload anomaly",
    "On-board computer anomaly",
    "Unknown anomaly",
}


@dataclass
class DiagnosisResult:
    affected_subsystem: str
    likely_fault: str
    severity: str
    reason: str
    supporting_evidence: list[str]
    confidence: float

    def to_dict(self) -> dict:
        return asdict(self)


def _features_text(feature_evidence: list[dict]) -> str:
    return " ".join(str(item.get("feature", "")).lower() for item in feature_evidence)


def _evidence_phrases(feature_evidence: list[dict]) -> list[str]:
    phrases = []
    for item in feature_evidence[:6]:
        feature = str(item.get("feature", "unknown feature")).replace("_", " ")
        direction = item.get("direction", "changed")
        phrases.append(f"{feature} was {direction} compared with the training baseline")
    return phrases


class DiagnosisEngine:
    def diagnose(
        self,
        feature_evidence: list[dict],
        ensemble_confidence: float,
        classifier_guess: str | None,
        supported_fault_classes: list[str] | None = None,
    ) -> DiagnosisResult:
        supported = set(supported_fault_classes or [])
        text = _features_text(feature_evidence)
        evidence = _evidence_phrases(feature_evidence)
        if ensemble_confidence < 0.45:
            return DiagnosisResult(
                "Unknown subsystem",
                "Diagnosis uncertain",
                "Medium",
                "The model found abnormal telemetry, but confidence is not sufficient to name a fault.",
                evidence,
                ensemble_confidence,
            )

        rule_fault = "Unknown anomaly"
        subsystem = "Unknown subsystem"
        reason = "The feature pattern does not match a specific subsystem rule."
        configured_match = match_subsystem_rule(feature_evidence, ensemble_confidence)
        if configured_match.error_type not in {"Unknown anomaly", "uncertain"}:
            rule_fault = configured_match.error_type
            subsystem = configured_match.affected_subsystem
            reason = configured_match.evidence

        if classifier_guess and classifier_guess not in {"uncertain", "0", "normal", "No clear anomaly detected"}:
            if not supported or classifier_guess in supported:
                rule_fault = classifier_guess if classifier_guess in FAULT_CLASSES else rule_fault
                reason += " The sequence classifier also supported this fault family."

        if supported and rule_fault not in supported and rule_fault != "Unknown anomaly":
            rule_fault = "Unknown anomaly"
            subsystem = "Unknown subsystem"
            reason = "The rule pattern was suggestive, but that fault class was not supported by training labels."

        severity = "Critical" if ensemble_confidence >= 0.9 else "High" if ensemble_confidence >= 0.72 else "Medium" if ensemble_confidence >= 0.5 else "Low"
        return DiagnosisResult(subsystem, rule_fault, severity, reason, evidence, ensemble_confidence)
