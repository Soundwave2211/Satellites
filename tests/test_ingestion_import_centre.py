from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pandas as pd

from backend.src.file_detection import DataType
from backend.src.ingestion.file_detector import classify_custom_columns
from backend.src.ingestion.schema_mapper import map_dataframe_to_internal
from backend.src.ingestion.source_registry import SOURCES, SourceDefinition
from backend.src.ingestion.upload_manager import store_upload
from backend.src.preprocessing import long_to_wide, wide_to_long
from backend.src.quality.data_quality import generate_quality_report


def test_source_registry_contains_required_sources() -> None:
    required = {
        "esa_anomaly",
        "opssat_ad",
        "nasa_smap_msl",
        "nasa_pcoe_battery",
        "tinygs_packets",
        "satnogs_observations",
        "satnogs_telemetry",
        "celestrak_active",
        "celestrak_satcat",
        "custom_uploads",
    }
    assert required.issubset(SOURCES)
    assert SOURCES["celestrak_active"].automatic_download is True
    assert SOURCES["opssat_ad"].automatic_download is False


def test_safe_upload_and_zip_extraction(tmp_path: Path) -> None:
    source = SourceDefinition(
        "tmp",
        "Tmp",
        "custom",
        "Telemetry Dataset",
        "tmp",
        "",
        False,
        False,
        False,
        ["file.csv"],
        [".csv", ".zip"],
        str(tmp_path / "raw"),
        str(tmp_path / "processed"),
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        zf.writestr("nested/file.csv", "timestamp,value\n2026-01-01,1\n")
        zf.writestr("../unsafe.py", "print('bad')\n")
    stored = store_upload(source, "../logs.zip", buffer.getvalue())
    assert Path(stored.stored_path).name.endswith("_logs.zip")
    assert len(stored.extracted_files) == 1
    assert stored.extracted_files[0].endswith("file.csv")


def test_celestrak_mapping_produces_orbit_schema() -> None:
    df = pd.DataFrame(
        {
            "OBJECT_NAME": ["TESTSAT"],
            "NORAD_CAT_ID": [12345],
            "EPOCH": ["2026-01-01"],
            "INCLINATION": [97.4],
            "APOGEE": [520],
            "PERIGEE": [510],
            "MEAN_MOTION": [15.2],
        }
    )
    mapped, metadata = map_dataframe_to_internal(df, DataType.ORBIT_CATALOGUE, "CelesTrak Active Satellites", "active_satellites.csv")
    assert "norad_id" in mapped.columns
    assert mapped.loc[0, "satellite_name"] == "TESTSAT"
    assert metadata["data_type"] == "Orbit catalogue"


def test_custom_telemetry_mapping_and_quality() -> None:
    df = pd.DataFrame(
        {
            "timestamp": ["2026-01-01T00:00:00Z", "2026-01-01T00:01:00Z"],
            "battery_voltage": [7.5, 7.4],
            "battery_temp": [22.0, 23.0],
            "gyro_x": [0.01, 0.02],
            "anomaly": [0, 1],
        }
    )
    groups = classify_custom_columns(df.columns)
    assert "battery_voltage" in groups["voltage"]
    assert "gyro_x" in groups["adcs"]
    mapped, _ = map_dataframe_to_internal(df, DataType.TELEMETRY, "Custom", "custom.csv")
    quality = generate_quality_report(mapped)
    assert quality.timestamp_available
    assert quality.quality_score >= 30


def test_long_wide_conversion() -> None:
    long_df = pd.DataFrame(
        {
            "timestamp": ["t0", "t0", "t1", "t1"],
            "channel": ["battery_voltage", "battery_temp", "battery_voltage", "battery_temp"],
            "value": [7.5, 22.0, 7.4, 23.0],
        }
    )
    wide = long_to_wide(long_df)
    assert "battery_voltage" in wide.columns
    roundtrip = wide_to_long(wide, ["timestamp"])
    assert {"parameter_name", "parameter_value"}.issubset(roundtrip.columns)


def test_missing_timestamp_quality_warning() -> None:
    report = generate_quality_report(pd.DataFrame({"voltage": [1.0, 1.1], "current": [0.1, 0.2]}))
    assert report.timestamp_available is False
    assert any("timestamp" in warning.lower() for warning in report.quality_warnings)
