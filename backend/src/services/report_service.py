from __future__ import annotations

import csv
import json
from pathlib import Path

from fastapi.responses import FileResponse
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from backend.src.core.config import get_settings
from backend.src.core.exceptions import ReportGenerationError
from backend.src.db import crud
from backend.src.services.analysis_service import get_analysis_result

DISCLAIMER = (
    "This software is an engineering decision-support tool. It is not certified for spacecraft operations. "
    "Final operational decisions must be made by qualified mission personnel."
)


def _report_dir(kind: str) -> Path:
    path = get_settings().report_dir / kind
    path.mkdir(parents=True, exist_ok=True)
    return path


def generate_report(db: Session, analysis_id: int, report_type: str):
    result = get_analysis_result(db, analysis_id)
    if not result:
        raise ReportGenerationError("Analysis run not found.")
    if report_type == "json":
        path = _report_dir("json") / f"analysis_{analysis_id}.json"
        payload = {**result, "disclaimer": DISCLAIMER}
        path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    elif report_type == "csv":
        path = _report_dir("csv") / f"analysis_{analysis_id}_anomalies.csv"
        anomalies = result.get("anomalies", [])
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["timestamp", "subsystem", "severity", "confidence", "fault_name", "recommended_actions", "disclaimer"])
            writer.writeheader()
            for anomaly in anomalies:
                writer.writerow(
                    {
                        "timestamp": anomaly.get("timestamp"),
                        "subsystem": anomaly.get("subsystem"),
                        "severity": anomaly.get("severity"),
                        "confidence": anomaly.get("confidence"),
                        "fault_name": anomaly.get("fault_name"),
                        "recommended_actions": "; ".join(anomaly.get("recommended_actions", [])),
                        "disclaimer": DISCLAIMER,
                    }
                )
    elif report_type == "pdf":
        path = _report_dir("pdf") / f"analysis_{analysis_id}.pdf"
        _write_pdf(path, result)
    elif report_type == "html":
        path = _report_dir("html") / f"analysis_{analysis_id}.html"
        _write_html(path, result)
    else:
        raise ReportGenerationError("report_type must be pdf, csv, html, or json.")
    return crud.create_report(db, analysis_run_id=analysis_id, report_type=report_type, file_path=str(path), status="ready")


def _write_pdf(path: Path, result: dict) -> None:
    c = canvas.Canvas(str(path), pagesize=letter)
    width, height = letter
    c.setFillColor(colors.HexColor("#0f172a"))
    c.rect(0, height - 150, width, 150, fill=True, stroke=False)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 22)
    c.drawString(48, height - 70, "SatLog Doctor Mission Health Report")
    c.setFont("Helvetica", 11)
    c.drawString(48, height - 98, DISCLAIMER[:120])
    c.drawString(48, height - 114, DISCLAIMER[120:])
    y = height - 185
    sections = [
        "Mission Summary",
        f"Analysis ID: {result['analysis_id']}",
        f"Overall health score: {result['overall_health_score']}",
        f"Risk level: {result['risk_level']}",
        f"Executive summary: {result['summary']}",
        "",
        "Subsystem / Anomaly Summary",
        f"Detected anomalies: {result['detected_anomaly_count']}",
        "Uncertainty notes: estimates are only shown when supported by available data.",
        "",
        "Recommendations:",
    ]
    for anomaly in result.get("anomalies", [])[:10]:
        sections.append(f"- {anomaly.get('fault_name')} | {anomaly.get('subsystem')} | {anomaly.get('severity')}")
        for action in anomaly.get("recommended_actions", [])[:3]:
            sections.append(f"  - {action}")
    sections.extend(["", "Appendix", "Full machine-readable JSON and anomaly-only CSV can be generated from the Reports API."])
    c.setFillColor(colors.black)
    for line in sections:
        c.setFont("Helvetica-Bold" if line in {"Mission Summary", "Subsystem / Anomaly Summary", "Recommendations:", "Appendix"} else "Helvetica", 11)
        c.drawString(48, y, str(line)[:110])
        y -= 16
        if y < 60:
            c.showPage()
            y = height - 50
    c.save()


def _write_html(path: Path, result: dict) -> None:
    anomalies = result.get("anomalies", [])
    rows = "\n".join(
        f"<tr><td>{a.get('timestamp','')}</td><td>{a.get('subsystem','')}</td><td>{a.get('severity','')}</td><td>{a.get('confidence','')}</td><td>{a.get('fault_name','')}</td></tr>"
        for a in anomalies
    )
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>SatLog Doctor Analysis {result['analysis_id']}</title>
  <style>
    body {{ font-family: Inter, Arial, sans-serif; margin: 32px; color: #172033; }}
    header {{ border-bottom: 3px solid #1d4ed8; margin-bottom: 24px; padding-bottom: 16px; }}
    .grid {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }}
    .card {{ border: 1px solid #d8dee9; border-radius: 8px; padding: 14px; }}
    table {{ border-collapse: collapse; width: 100%; margin-top: 18px; }}
    th, td {{ border-bottom: 1px solid #e5e7eb; text-align: left; padding: 8px; }}
    .disclaimer {{ background: #fff7ed; border-left: 4px solid #f97316; padding: 12px; margin-top: 24px; }}
  </style>
</head>
<body>
  <header>
    <h1>SatLog Doctor Mission Health Report</h1>
    <p>{result.get('summary', '')}</p>
  </header>
  <section class="grid">
    <div class="card"><strong>Health score</strong><br>{result.get('overall_health_score')}</div>
    <div class="card"><strong>Risk level</strong><br>{result.get('risk_level')}</div>
    <div class="card"><strong>Anomalies</strong><br>{result.get('detected_anomaly_count')}</div>
  </section>
  <h2>Anomaly Summary</h2>
  <table>
    <thead><tr><th>Timestamp</th><th>Subsystem</th><th>Severity</th><th>Confidence</th><th>Fault</th></tr></thead>
    <tbody>{rows}</tbody>
  </table>
  <p class="disclaimer">{DISCLAIMER}</p>
</body>
</html>"""
    path.write_text(html, encoding="utf-8")


def list_reports(db: Session):
    return crud.list_reports(db)


def report_file_response(db: Session, report_id: int):
    from backend.src.db.models import Report

    row = db.get(Report, report_id)
    if not row or not Path(row.file_path).exists():
        raise ReportGenerationError("Report not found.")
    return FileResponse(row.file_path, filename=Path(row.file_path).name)
