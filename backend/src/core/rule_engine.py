from __future__ import annotations

from dataclasses import dataclass

from backend.src.core.config_loader import load_yaml_config, recommendation_rules


@dataclass(frozen=True)
class RuleMatch:
    error_type: str
    affected_subsystem: str
    affected_part: str
    severity: str
    evidence: str
    recommended_checks: list[str]


def _feature_text(evidence: list[dict]) -> str:
    return " ".join(str(item.get("feature", "")).lower() for item in evidence)


def _has_any(text: str, terms: list[str]) -> bool:
    return any(str(term).lower() in text for term in terms)


def match_subsystem_rule(evidence: list[dict], confidence: float) -> RuleMatch:
    recommendations = recommendation_rules()
    if confidence < 0.45:
        return RuleMatch(
            "uncertain",
            "Unknown subsystem",
            "Unknown satellite part",
            "Unknown",
            "Low confidence because required telemetry channels were missing, conflicting, or weak.",
            recommendations.get("Unknown subsystem", ["Review the raw datalog and compare with a nominal pass."]),
        )

    config = load_yaml_config("rules.yaml")
    text = _feature_text(evidence)
    for rule in config.get("rules", []):
        any_features = [str(item).lower() for item in rule.get("any_features", [])]
        all_groups = [str(item).lower() for item in rule.get("all_feature_groups", [])]
        if any_features and not _has_any(text, any_features):
            continue
        if all_groups and not all(_has_any(text, [group, "temp" if group == "thermal" else group]) for group in all_groups):
            continue
        subsystem = str(rule.get("subsystem", "Unknown subsystem"))
        return RuleMatch(
            str(rule.get("name", "Unknown anomaly")),
            subsystem,
            str(rule.get("affected_part", "Unknown satellite part")),
            str(rule.get("severity", "Medium")),
            str(rule.get("evidence", "Configured rule matched the feature pattern.")),
            recommendations.get(subsystem, recommendations.get("Unknown subsystem", [])),
        )

    unknown = config.get("unknown", {})
    subsystem = str(unknown.get("subsystem", "Unknown subsystem"))
    return RuleMatch(
        str(unknown.get("name", "Unknown anomaly")),
        subsystem,
        str(unknown.get("affected_part", "Unknown satellite part")),
        str(unknown.get("severity", "Medium")),
        str(unknown.get("evidence", "No configured subsystem rule matched.")),
        recommendations.get(subsystem, recommendations.get("Unknown subsystem", [])),
    )
