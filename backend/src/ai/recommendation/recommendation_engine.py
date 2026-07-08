from __future__ import annotations


def build_recommendations(likely_fault: str, subsystem: str, uncertainty: str) -> dict:
    if likely_fault == "Diagnosis uncertain" or uncertainty == "high":
        return {
            "priority": "Engineering review",
            "immediate_checks": ["Review highlighted telemetry rows", "Compare with the previous nominal pass", "Check data quality and timestamp alignment"],
            "possible_causes": ["unseen operating mode", "sensor or parsing issue", "early-stage anomaly"],
            "engineering_actions": ["Do not automate recovery from this result alone", "Ask subsystem engineer to review supporting evidence"],
        }
    text = f"{likely_fault} {subsystem}".lower()
    if "battery" in text or "power" in text:
        return {
            "priority": "High",
            "immediate_checks": ["Battery temperature trend", "Bus voltage trend", "Current draw", "Charging cycle", "Recent eclipse operations"],
            "possible_causes": ["battery overheating", "abnormal discharge", "charging regulation issue", "unexpected payload load"],
            "engineering_actions": ["Reduce payload power if mission rules allow", "Inspect charging cycle", "Review eclipse operations"],
        }
    if "communication" in text:
        return {
            "priority": "Medium",
            "immediate_checks": ["Antenna state", "RSSI/SNR trend", "Transmitter configuration", "Ground station pass log"],
            "possible_causes": ["weak link margin", "antenna pointing issue", "packet corruption", "ground station mismatch"],
            "engineering_actions": ["Verify transmitter settings", "Retry downlink conservatively", "Inspect RSSI trend"],
        }
    if "adcs" in text or "attitude" in text:
        return {
            "priority": "High",
            "immediate_checks": ["Gyro readings", "Magnetometer readings", "Reaction wheel speeds", "Recent manoeuvre commands"],
            "possible_causes": ["orientation sensor drift", "reaction wheel saturation", "magnetic disturbance"],
            "engineering_actions": ["Avoid precision pointing until reviewed", "Compare sensors against expected attitude profile"],
        }
    return {
        "priority": "Medium",
        "immediate_checks": ["Top anomalous rows", "Recent commands", "Mode transitions", "Ground contact logs"],
        "possible_causes": ["unknown anomaly", "data quality issue", "unseen mission mode"],
        "engineering_actions": ["Manual engineering review recommended", "Monitor next pass for trend growth"],
    }

