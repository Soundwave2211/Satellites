from backend.src.file_detection import DataSource, DataType, FileKind, build_detection, detect_file_kind


def test_detects_csv_and_celestrak_catalogue() -> None:
    detection = build_detection("satcat.csv", FileKind.CSV, ["OBJECT_NAME", "NORAD_CAT_ID", "APOGEE", "PERIGEE"])
    assert detect_file_kind("satcat.csv") == FileKind.CSV
    assert detection.source == DataSource.CELESTRAK
    assert detection.data_type == DataType.ORBIT_CATALOGUE


def test_detects_custom_packet_log() -> None:
    detection = build_detection("radio.csv", FileKind.CSV, ["timestamp", "rssi", "snr", "packet_loss"])
    assert detection.data_type == DataType.PACKET

