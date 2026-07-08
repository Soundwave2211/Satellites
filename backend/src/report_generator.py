from __future__ import annotations

import csv
import io
import json


def plain_language_report(error_detected: bool, diagnosis: dict, uncertainty: str) -> str:
    if not error_detected:
        return "No strong anomaly pattern was detected. Continue monitoring, especially if this file covers a critical mission phase."
    if diagnosis["error_type"] == "uncertain":
        return "The system detected unusual behaviour, but the evidence is not strong enough to name a specific fault. Treat this as an uncertain warning and review the highlighted rows."
    return (
        f"The model detected a pattern consistent with {diagnosis['error_type'].lower()}. "
        f"The most likely affected area is {diagnosis['affected_part']}. "
        f"This conclusion has {uncertainty} uncertainty and should be checked against mission context."
    )


def generate_json_report(result: dict) -> str:
    return json.dumps(result, indent=2, default=str)


def generate_csv_report(result: dict) -> str:
    output = io.StringIO()
    rows = result.get("anomalous_rows", [])
    if not rows:
        writer = csv.writer(output)
        writer.writerow(["message"])
        writer.writerow(["No anomalous rows were detected."])
        return output.getvalue()
    fieldnames = list(rows[0].keys())
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def generate_pdf_text_report(result: dict) -> bytes:
    """Generate a minimal valid PDF health report without extra dependencies."""
    lines = [
        "SatLog Doctor Health Assessment",
        "=" * 34,
        f"Satellite type: {result.get('satellite_type')}",
        f"Health score: {result.get('overall_health_score')}",
        f"Detected error: {result.get('likely_error_type')}",
        f"Subsystem: {result.get('affected_subsystem')}",
        f"Severity: {result.get('severity')}",
        f"Confidence: {result.get('confidence')}%",
        f"Uncertainty: {result.get('uncertainty')}",
        "",
        "Explanation:",
        str(result.get("explanation", "")),
        "",
        "Recommended corrective actions:",
    ]
    lines.extend(f"- {item}" for item in result.get("recommended_corrective_actions", []))
    text_commands = ["BT", "/F1 11 Tf", "50 780 Td", "14 TL"]
    for line in lines[:48]:
        text_commands.append(f"({_pdf_escape(line[:110])}) Tj")
        text_commands.append("T*")
    text_commands.append("ET")
    stream = "\n".join(text_commands).encode("utf-8")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    output = io.BytesIO()
    output.write(b"%PDF-1.4\n")
    offsets = [0]
    for idx, obj in enumerate(objects, start=1):
        offsets.append(output.tell())
        output.write(f"{idx} 0 obj\n".encode("ascii"))
        output.write(obj)
        output.write(b"\nendobj\n")
    xref = output.tell()
    output.write(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    output.write(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.write(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.write(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii")
    )
    return output.getvalue()
