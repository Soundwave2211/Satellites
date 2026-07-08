from fastapi.testclient import TestClient
from io import BytesIO
from zipfile import ZipFile

from backend.app import app


client = TestClient(app)


def test_backend_health_and_registry_endpoints():
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    database = client.get("/api/health/database")
    assert database.status_code == 200
    assert database.json()["status"] == "ok"

    models = client.get("/api/models")
    assert models.status_code == 200
    assert isinstance(models.json(), list)


def test_upload_lifecycle_endpoint():
    csv_bytes = b"timestamp,battery_voltage,battery_temp,current\n2026-01-01T00:00:00Z,7.6,22.1,0.4\n"
    upload = client.post("/api/upload", files={"file": ("unit_test_upload.csv", csv_bytes, "text/csv")})
    assert upload.status_code == 200
    upload_payload = upload.json()
    file_id = upload_payload["id"]
    assert upload_payload["original_filename"] == "unit_test_upload.csv"
    assert upload_payload["status"] == "uploaded"

    detail = client.get(f"/api/uploads/{file_id}")
    assert detail.status_code == 200
    assert detail.json()["id"] == file_id

    uploads = client.get("/api/uploads")
    assert uploads.status_code == 200
    assert any(item["id"] == file_id for item in uploads.json())

    deleted = client.delete(f"/api/uploads/{file_id}")
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True


def test_final_operations_endpoints():
    profiles = client.get("/api/config/profiles")
    assert profiles.status_code == 200
    assert "CubeSat" in profiles.json()

    adapters = client.get("/api/live/adapters")
    assert adapters.status_code == 200
    assert any(item["name"] == "Yamcs" for item in adapters.json()["adapters"])

    search = client.get("/api/search?q=battery")
    assert search.status_code == 200
    assert {"anomalies", "uploads", "analyses"}.issubset(search.json())

    system = client.get("/api/system/health")
    assert system.status_code == 200
    assert "counts" in system.json()


def test_global_model_training_requires_admin_token():
    response = client.post("/api/training/start")
    assert response.status_code == 403


def test_user_local_model_routes_and_telemetry_ingest():
    local_models = client.get("/api/models/local/mine", headers={"X-User-ID": "unit-team"})
    assert local_models.status_code == 200
    assert isinstance(local_models.json(), list)

    payload = {"rows": [{"timestamp": "2026-07-08T12:00:00Z", "VBAT": 7.4, "battery_temp": 29.0, "rssi": -91}]}
    ingest = client.post("/api/telemetry/ingest?analyse=false&source_name=unit-source", json=payload, headers={"X-User-ID": "unit-team"})
    assert ingest.status_code == 200
    assert ingest.json()["rows_received"] == 1
    assert ingest.json()["uploaded_file_id"] > 0


def test_unsafe_zip_upload_is_rejected():
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        archive.writestr("../escape.csv", "timestamp,value\n2026-01-01,1\n")
    response = client.post("/api/upload", files={"file": ("unsafe.zip", buffer.getvalue(), "application/zip")})
    assert response.status_code == 400
