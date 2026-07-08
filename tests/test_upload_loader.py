from pathlib import Path

from backend.src.data_loader import load_upload
from backend.src.file_detection import FileKind


def test_load_upload_maps_sample_csv() -> None:
    content = Path("data/sample_uploads/synthetic_satellite_datalog.csv").read_bytes()
    mapped, report, detection = load_upload(content, "synthetic_satellite_datalog.csv")
    assert len(mapped) > 0
    assert detection.kind == FileKind.CSV
    assert "current_draw" in report.feature_groups["current"]
