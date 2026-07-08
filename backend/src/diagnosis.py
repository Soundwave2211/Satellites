from __future__ import annotations

from typing import Dict, List

from backend.src.core.rule_engine import match_subsystem_rule


SUBSYSTEMS = [
    "Power system / EPS",
    "Battery",
    "Solar panels",
    "Thermal control",
    "ADCS / attitude control",
    "Communication system",
    "Payload",
    "On-board computer",
    "Propulsion",
    "Ground link / packet reception",
    "Unknown subsystem",
]


def _has(evidence: List[dict], *terms: str) -> bool:
    names = " ".join(item["feature"].lower() for item in evidence)
    return any(term in names for term in terms)


def diagnose(evidence: List[dict], confidence: float, classifier_guess: str = "uncertain") -> Dict:
    match = match_subsystem_rule(evidence, confidence)
    if confidence < 0.45:
        return {
            "error_type": match.error_type,
            "affected_subsystem": match.affected_subsystem,
            "affected_part": match.affected_part,
            "severity": match.severity,
            "evidence": match.evidence,
            "recommended_checks": match.recommended_checks,
        }

    if match.error_type not in {"Unknown anomaly", "uncertain"}:
        return {
            "error_type": match.error_type,
            "affected_subsystem": match.affected_subsystem,
            "affected_part": match.affected_part,
            "severity": match.severity,
            "evidence": match.evidence,
            "recommended_checks": match.recommended_checks,
        }

    if _has(evidence, "battery", "voltage", "current") and _has(evidence, "temp", "thermal"):
        return {
            "error_type": "Battery thermal anomaly",
            "affected_subsystem": "Power system / EPS",
            "affected_part": "Electrical Power System, battery module",
            "severity": "High",
            "evidence": "battery or bus electrical values changed together with abnormal thermal readings",
            "recommended_checks": ["battery temperature trend", "current draw", "recent eclipse period", "charging cycle", "EPS logs"],
        }
    if _has(evidence, "packet", "signal", "rssi", "snr", "link"):
        return {
            "error_type": "Communication or ground-link anomaly",
            "affected_subsystem": "Communication system",
            "affected_part": "radio, antenna path, or ground link",
            "severity": "Medium",
            "evidence": "packet or signal features were among the strongest abnormal values",
            "recommended_checks": ["packet loss windows", "RSSI/SNR trend", "antenna pointing", "ground station pass log"],
        }
    if _has(evidence, "gyro", "mag", "attitude", "roll", "pitch", "yaw"):
        return {
            "error_type": "Attitude control anomaly",
            "affected_subsystem": "ADCS / attitude control",
            "affected_part": "ADCS sensors or attitude controller",
            "severity": "High",
            "evidence": "attitude or orientation-related features drifted away from normal behaviour",
            "recommended_checks": ["gyro readings", "magnetometer readings", "reaction wheel state", "recent manoeuvre commands"],
        }
    if _has(evidence, "cpu", "reset", "obc", "gap"):
        return {
            "error_type": "On-board computer telemetry anomaly",
            "affected_subsystem": "On-board computer",
            "affected_part": "flight computer or telemetry logger",
            "severity": "Medium",
            "evidence": "computer/reset indicators or telemetry gaps were abnormal",
            "recommended_checks": ["reset counters", "watchdog logs", "filesystem health", "telemetry timing gaps"],
        }
    if classifier_guess and classifier_guess != "uncertain":
        return {
            "error_type": classifier_guess,
            "affected_subsystem": "Unknown subsystem",
            "affected_part": "Subsystem not confidently mapped",
            "severity": "Medium",
            "evidence": "the supervised sequence classifier recognised a historical fault pattern",
            "recommended_checks": ["inspect top anomalous rows", "compare against labelled historical cases", "check subsystem logs"],
        }
    return {
        "error_type": "Unknown anomaly",
        "affected_subsystem": "Unknown subsystem",
        "affected_part": "Unknown satellite part",
        "severity": "Medium",
        "evidence": "several model scores were abnormal, but feature patterns did not match a specific subsystem rule",
        "recommended_checks": ["inspect the highest scoring rows", "review recent commands", "compare with nominal telemetry"],
    }
