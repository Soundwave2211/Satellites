import json

from backend.src.report_generator import generate_csv_report, generate_json_report, generate_pdf_text_report


def test_report_generators_return_downloadable_content() -> None:
    result = {
        "satellite_type": "CubeSat",
        "overall_health_score": 82,
        "likely_error_type": "No clear anomaly detected",
        "affected_subsystem": "Unknown subsystem",
        "severity": "Nominal",
        "confidence": 73,
        "uncertainty": "medium",
        "explanation": "No strong anomaly pattern was detected.",
        "recommended_corrective_actions": ["Continue monitoring."],
        "anomalous_rows": [{"timestamp": "t0", "anomaly_score": 0.7}],
    }
    assert json.loads(generate_json_report(result))["overall_health_score"] == 82
    assert "anomaly_score" in generate_csv_report(result)
    assert generate_pdf_text_report(result).startswith(b"%PDF-")

