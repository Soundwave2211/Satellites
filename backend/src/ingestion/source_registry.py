from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path


INGESTION_ROOT = Path("backend/data")
RAW_ROOT = INGESTION_ROOT / "raw"
PROCESSED_ROOT = INGESTION_ROOT / "processed"
QUALITY_ROOT = INGESTION_ROOT / "quality_reports"
LOG_ROOT = INGESTION_ROOT / "import_logs"


@dataclass(frozen=True)
class SourceDefinition:
    source_id: str
    display_name: str
    source_type: str
    simple_type: str
    description: str
    official_url: str
    automatic_download: bool
    requires_login: bool
    requires_api_key: bool
    expected_files: list[str]
    accepted_extensions: list[str]
    raw_folder: str
    processed_folder: str

    def to_dict(self) -> dict:
        return asdict(self)


SOURCES: dict[str, SourceDefinition] = {
    "esa_anomaly": SourceDefinition(
        "esa_anomaly",
        "ESA Anomaly Dataset",
        "anomaly benchmark telemetry",
        "Anomaly Dataset",
        "Mission anomaly benchmark data with telemetry channels and labels.",
        "https://kelvins.esa.int/",
        False,
        False,
        False,
        ["mission ZIP files", "labels.csv", "channels.csv"],
        [".csv", ".zip", ".parquet", ".json"],
        str(RAW_ROOT / "esa_anomaly"),
        str(PROCESSED_ROOT / "anomaly"),
    ),
    "opssat_ad": SourceDefinition(
        "opssat_ad",
        "OPSSAT-AD",
        "satellite telemetry segments and engineered features",
        "Telemetry Dataset",
        "OPSSAT anomaly-detection files such as dataset.csv and segments.csv.",
        "https://zenodo.org/",
        False,
        False,
        False,
        ["dataset.csv", "segments.csv"],
        [".csv", ".zip", ".parquet"],
        str(RAW_ROOT / "opssat_ad"),
        str(PROCESSED_ROOT / "telemetry"),
    ),
    "nasa_smap_msl": SourceDefinition(
        "nasa_smap_msl",
        "NASA SMAP/MSL Anomaly Dataset",
        "spacecraft telemetry anomaly benchmark",
        "Anomaly Dataset",
        "NASA spacecraft telemetry benchmark with training, test, labels, and metadata files.",
        "https://s3-us-west-2.amazonaws.com/telemanom/data.zip",
        False,
        False,
        False,
        ["training files", "test files", "labels file", "metadata file"],
        [".csv", ".npy", ".json", ".zip", ".txt"],
        str(RAW_ROOT / "nasa_smap_msl"),
        str(PROCESSED_ROOT / "anomaly"),
    ),
    "nasa_pcoe_battery": SourceDefinition(
        "nasa_pcoe_battery",
        "NASA PCoE Battery Dataset",
        "battery degradation data",
        "Battery Dataset",
        "Battery aging and degradation data useful for battery health modelling.",
        "https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/",
        False,
        False,
        False,
        ["battery dataset ZIP", "extracted battery CSV/MAT files"],
        [".csv", ".xlsx", ".json", ".zip", ".mat"],
        str(RAW_ROOT / "nasa_pcoe_battery"),
        str(PROCESSED_ROOT / "battery"),
    ),
    "tinygs_packets": SourceDefinition(
        "tinygs_packets",
        "TinyGS Packets",
        "radio packet data",
        "Radio Packet Dataset",
        "TinyGS packet exports. May not contain full engineering telemetry.",
        "https://tinygs.com/",
        False,
        True,
        False,
        ["packets CSV", "Kaggle ZIP export"],
        [".csv", ".json", ".zip", ".parquet"],
        str(RAW_ROOT / "tinygs_packets"),
        str(PROCESSED_ROOT / "packets"),
    ),
    "satnogs_observations": SourceDefinition(
        "satnogs_observations",
        "SatNOGS Observations",
        "observation/contact/pass metadata",
        "Observation Metadata",
        "Ground-station observation metadata from the public SatNOGS API.",
        "https://network.satnogs.org/api/observations/",
        True,
        False,
        False,
        ["raw JSON pages from API"],
        [".json", ".csv", ".zip"],
        str(RAW_ROOT / "satnogs_observations"),
        str(PROCESSED_ROOT / "observations"),
    ),
    "satnogs_telemetry": SourceDefinition(
        "satnogs_telemetry",
        "SatNOGS Telemetry",
        "decoded satellite telemetry frames where available",
        "Telemetry Dataset",
        "Decoded SatNOGS telemetry frames when available. Coverage varies by satellite.",
        "https://db.satnogs.org/",
        False,
        False,
        False,
        ["decoded telemetry CSV/JSON export"],
        [".csv", ".json", ".zip", ".parquet"],
        str(RAW_ROOT / "satnogs_telemetry"),
        str(PROCESSED_ROOT / "telemetry"),
    ),
    "celestrak_active": SourceDefinition(
        "celestrak_active",
        "CelesTrak Active Satellites",
        "orbit data",
        "Orbit Catalogue",
        "Active satellite orbit elements. This is not health telemetry.",
        "https://celestrak.org/NORAD/elements/gp.php?GROUP=active&FORMAT=csv",
        True,
        False,
        False,
        ["active_satellites.csv"],
        [".csv"],
        str(RAW_ROOT / "celestrak"),
        str(PROCESSED_ROOT / "orbit"),
    ),
    "celestrak_all_gp": SourceDefinition(
        "celestrak_all_gp",
        "CelesTrak All GP",
        "orbit data",
        "Orbit Catalogue",
        "General perturbations orbit catalogue. This is not health telemetry.",
        "https://celestrak.org/NORAD/elements/index.php?FORMAT=csv",
        True,
        False,
        False,
        ["celestrak_all_gp.csv"],
        [".csv"],
        str(RAW_ROOT / "celestrak"),
        str(PROCESSED_ROOT / "orbit"),
    ),
    "celestrak_satcat": SourceDefinition(
        "celestrak_satcat",
        "CelesTrak SATCAT",
        "satellite catalogue metadata",
        "Satellite Metadata",
        "Satellite catalogue metadata. This is not health telemetry.",
        "https://celestrak.org/satcat/search.php",
        False,
        False,
        False,
        ["satcat.csv"],
        [".csv", ".zip"],
        str(RAW_ROOT / "celestrak"),
        str(PROCESSED_ROOT / "catalogue"),
    ),
    "custom_uploads": SourceDefinition(
        "custom_uploads",
        "Custom User Telemetry Logs",
        "unknown telemetry format requiring schema detection",
        "Telemetry Dataset",
        "Mission-specific logs with automatic column classification and schema mapping.",
        "",
        False,
        False,
        False,
        ["CSV, Excel, JSON, Parquet, TXT/log, or ZIP files"],
        [".csv", ".xlsx", ".xls", ".json", ".parquet", ".txt", ".log", ".zip"],
        str(RAW_ROOT / "custom_uploads"),
        str(PROCESSED_ROOT / "telemetry"),
    ),
}


def get_source(source_id: str) -> SourceDefinition:
    if source_id not in SOURCES:
        raise KeyError(f"Unknown source_id: {source_id}")
    return SOURCES[source_id]


def ensure_ingestion_directories() -> None:
    for root in [RAW_ROOT, PROCESSED_ROOT, QUALITY_ROOT, LOG_ROOT]:
        root.mkdir(parents=True, exist_ok=True)
    for source in SOURCES.values():
        Path(source.raw_folder).mkdir(parents=True, exist_ok=True)
        Path(source.processed_folder).mkdir(parents=True, exist_ok=True)
