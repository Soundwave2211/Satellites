from __future__ import annotations


def corrective_actions(error_type: str, subsystem: str, uncertainty: str) -> list[str]:
    if uncertainty == "high":
        return [
            "Do not execute automated recovery based only on this result.",
            "Review highlighted rows with the flight operations lead.",
            "Compare against the last known nominal pass before changing spacecraft state.",
        ]
    text = f"{error_type} {subsystem}".lower()
    if "battery" in text or "power" in text or "eps" in text:
        return [
            "Reduce non-essential loads if mission rules allow.",
            "Check charge/discharge limits and recent eclipse periods.",
            "Schedule a focused EPS telemetry review before the next high-load activity.",
        ]
    if "communication" in text or "ground" in text or "packet" in text:
        return [
            "Verify ground station configuration and pass timing.",
            "Check antenna deployment/state and radio link budget assumptions.",
            "Retry downlink with conservative data rate settings if available.",
        ]
    if "attitude" in text or "orientation" in text or "adcs" in text:
        return [
            "Review recent pointing commands and actuator states.",
            "Compare gyro and magnetometer readings against expected attitude profile.",
            "Avoid precision-pointing operations until drift is understood.",
        ]
    return [
        "Inspect anomalous rows and surrounding telemetry context.",
        "Check recent commands, mode transitions, and ground contact logs.",
        "Escalate if anomaly scores continue rising in later passes.",
    ]


def possible_causes(error_type: str, subsystem: str) -> list[str]:
    text = f"{error_type} {subsystem}".lower()
    if "battery" in text:
        return ["abnormal discharge", "charging cycle issue", "thermal stress", "unexpected payload load"]
    if "communication" in text:
        return ["weak ground link", "antenna pointing issue", "radio configuration mismatch", "packet corruption"]
    if "attitude" in text or "adcs" in text:
        return ["sensor drift", "reaction wheel saturation", "magnetometer disturbance", "recent manoeuvre"]
    if "computer" in text or "obc" in text:
        return ["watchdog reset", "telemetry logger gap", "software task fault", "storage pressure"]
    return ["unknown external disturbance", "sensor outlier", "unseen mission mode", "data quality issue"]

