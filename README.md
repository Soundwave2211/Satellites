# SatLog Doctor

SatLog Doctor is a full-stack AI satellite health monitoring platform for importing datasets, training anomaly/fault models, analysing uploaded telemetry, explaining likely subsystem faults in plain language, and generating engineering reports.

It is designed for CubeSats, PocketQubes, and custom satellites. It does not claim operational certification or perfect accuracy.

> This software is an engineering decision-support tool. It is not certified for spacecraft operations. Final operational decisions must be made by qualified mission personnel.

## Features

- Dataset import centre for public, manual, and custom telemetry/catalogue sources.
- AI training pipeline with tabular, sequence, unsupervised, and RUL-aware components.
- Calibrated tabular classifier confidence where labels support calibration.
- Multi-strategy ensemble: weighted average, soft voting, and majority voting.
- Upload and analyse telemetry logs through API or React dashboard.
- User-local training from uploaded datalogs, without overwriting the shared baseline model.
- REST telemetry ingest endpoint for external apps that produce telemetry data.
- Rule-backed subsystem diagnosis using YAML configuration.
- Plain-English evidence, uncertainty reason, severity, and engineering checks.
- Stored history for uploads, analyses, training runs, model versions, and reports.
- JSON, anomaly-only CSV, professional PDF, and HTML reports.
- Search/filter endpoints for analyses, anomalies, uploads, severity, subsystem, satellite, and confidence.
- Bulk analysis endpoint for multiple telemetry files.
- Plugin interfaces for parsers, satellite profiles, models, recommendations, and report templates.
- Future live telemetry adapter catalog for Yamcs, OpenC3 COSMOS, NASA Open MCT, InfluxDB, TimescaleDB, MQTT, Kafka, RabbitMQ, and WebSockets.

## Architecture

```text
frontend/ React mission dashboard
backend/  FastAPI, SQLAlchemy, AI training/inference, reports, storage
config/   YAML telemetry aliases, profiles, rules, units, severity, model defaults
data/     raw, processed, and sample datasets
tests/    backend/API/AI/import/report tests
docker/   Docker assets
```

Core backend flow:

```text
upload -> schema mapping -> preprocessing -> model ensemble -> rule diagnosis -> persisted analysis -> reports
```

See `documentation/architecture.md` for more detail.

## Screenshots

Place screenshots in `documentation/screenshots/`:

- Dashboard overview
- Import Data page
- Upload Telemetry page
- Analysis results
- Reports page
- Models page

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Frontend:

```bash
cd frontend
npm install
```

Optional environment file:

```bash
cp backend/.env.example backend/.env
```

## Dataset Setup

Put raw datasets in `data/raw` or use the Import Data page/API. Processed outputs are stored under `backend/data/processed`.

Supported upload formats:

- CSV
- Excel
- JSON
- Parquet
- TXT/log
- ZIP containing supported files

Telemetry aliases and custom channel mappings live in `config/telemetry_mapping.yaml`.

## Training

Normal users should train local/private models from uploaded datalogs. Pass a stable user or team identifier in `X-User-ID`; artifacts are stored under `backend/saved_models/users/{user}` and do not overwrite the global baseline.

```bash
curl -X POST http://127.0.0.1:8000/api/training/local/start \
  -H "Content-Type: application/json" \
  -H "X-User-ID: team-alpha" \
  -d '{"uploaded_file_ids":[1,2,3]}'
```

Background local training:

```bash
curl -X POST http://127.0.0.1:8000/api/training/local/start-background \
  -H "Content-Type: application/json" \
  -H "X-User-ID: team-alpha" \
  -d '{"uploaded_file_ids":[1,2,3]}'
```

Global retraining is admin-only. Set `ADMIN_API_TOKEN` in `backend/.env`, then send `X-Admin-Token` to use `/api/training/start`, `/api/training/start-background`, global model activation, or global model deletion. If no admin token is configured, global write operations are blocked.

Training settings live in `config/model_defaults.yaml`.

## Running

Backend:

```bash
source .venv/bin/activate
uvicorn backend.app:app --reload
```

Frontend:

```bash
cd frontend
npm run dev
```

Open the Vite URL, usually `http://127.0.0.1:5173`.

## Website And App Downloads

The root website is the public SatLog Doctor download portal. It presents desktop builds for Windows, macOS, and Linux, plus telemetry-app extension manifests for Yamcs, OpenC3 COSMOS, Open MCT, MQTT, Kafka/RabbitMQ, and CSV watch-folder workflows.

The browser-based mission console is available at:

```text
http://127.0.0.1:5173/app
```

This repository ships local manifest files under `frontend/public/downloads/` so the downloader works during development. For a public release, attach signed installers, packages, and extension bundles from CI/release artifacts.

## Using The Website

1. Open the downloader at the Vite root URL.
2. Choose a desktop build or telemetry-app extension manifest.
3. Open the mission console at `/app`.
4. Import or upload datasets.
5. Train models.
6. Upload telemetry.
7. Choose `CubeSat`, `PocketQube`, or `Custom`.
8. Analyse the datalog.
9. Review health score, risk, anomalies, evidence, uncertainty, recommended checks, and timeline.
10. Generate PDF, CSV, JSON, or HTML reports.
11. Reopen previous analyses from history.

## API

OpenAPI docs are available at:

```text
http://127.0.0.1:8000/docs
```

Important endpoints:

- `GET /api/health`
- `GET /api/system/health`
- `POST /api/upload`
- `POST /api/analyse`
- `POST /api/analyse-upload`
- `POST /api/bulk-analysis`
- `POST /api/training/local/start`
- `POST /api/training/local/start-background`
- `POST /api/training/start` admin-only global baseline training
- `POST /api/training/start-background` admin-only global background training
- `GET /api/models`
- `GET /api/models/local/mine`
- `POST /api/models/local/{id}/activate`
- `DELETE /api/models/local/{id}`
- `POST /api/models/{id}/activate`
- `DELETE /api/models/{id}` admin-only global deletion
- `POST /api/telemetry/ingest`
- `GET /api/search`
- `GET /api/logs`
- `GET /api/live/adapters`
- `POST /api/reports/{analysis_id}/pdf`
- `POST /api/reports/{analysis_id}/csv`
- `POST /api/reports/{analysis_id}/json`
- `POST /api/reports/{analysis_id}/html`

Legacy compatibility endpoints remain available:

- `GET /health`
- `POST /train`
- `POST /predict`
- `POST /reports/{format}`

## External Telemetry Apps

Apps that already collect telemetry can send JSON rows directly:

```bash
curl -X POST "http://127.0.0.1:8000/api/telemetry/ingest?satellite_type=CubeSat&analyse=true&source_name=my-telemetry-app" \
  -H "Content-Type: application/json" \
  -H "X-User-ID: team-alpha" \
  -d '{"rows":[{"timestamp":"2026-07-08T12:00:00Z","VBAT":7.4,"battery_temp":31.2,"rssi":-92}]}'
```

The ingest endpoint stores the payload as an uploaded datalog, maps telemetry aliases such as `VBAT` into the internal schema, and analyses it using the caller's local model if available.

## Reports

Report outputs are stored under:

```text
backend/reports/pdf/
backend/reports/csv/
backend/reports/json/
backend/reports/html/
```

CSV reports contain only anomalous rows. JSON reports are machine-readable. PDF and HTML reports include mission summary, health score, anomaly summary, recommendations, appendix notes, and the required engineering disclaimer.

## Plugins

Plugin interfaces are defined in `backend/src/plugins/base.py`.

Plugins may add:

- telemetry parsers
- satellite profiles
- model implementations
- recommendation rules
- report templates

Place trusted plugin packages under `plugins/`. See `documentation/plugin-guide.md`.

## Custom Satellites

Users can define custom telemetry channels, subsystem names, thresholds, units, and labels without editing Python code.

Edit:

- `config/telemetry_mapping.yaml`
- `config/subsystems.yaml`
- `config/recommendations.yaml`
- `config/severity.yaml`
- `config/units.yaml`
- `config/rules.yaml`

See `documentation/custom-satellite-guide.md`.

## Docker

```bash
docker compose up --build
```

The root Compose file starts backend, frontend, and Postgres services.

## Temporary Public Demo Hosting

For a quick public demo, use Cloudflare Tunnel. Do not use ngrok for this project.

1. Install `cloudflared`.
2. Run the backend locally:

```bash
uvicorn backend.app:app --reload
```

3. Run the frontend locally:

```bash
cd frontend
npm run dev
```

4. Start a temporary tunnel to the frontend:

```bash
cloudflared tunnel --url http://localhost:5173
```

5. Copy the generated public URL.

Alternatives:

- LocalTunnel
- Tailscale Funnel
- Render
- Railway
- Fly.io

## Testing

```bash
source .venv/bin/activate
pytest tests
```

Frontend build:

```bash
cd frontend
npm run build
```

CI configuration is in `.github/workflows/ci.yml`.

## Limitations

- Confidence is calibrated only when labelled data is sufficient.
- "High accuracy" depends on mission-specific labelled data, representative normal data, sensor coverage, and calibration. The system prioritises recall for serious anomalies and returns uncertainty instead of guessing.
- RUL is estimated only when explicit RUL/degradation labels exist. Otherwise the system reports risk trend only.
- Pseudo-labels from unsupervised methods are marked as pseudo-labels, not ground truth.
- Live telemetry integrations are adapter-ready but not fully implemented.
- Thresholds must be calibrated with mission-specific nominal and fault data before operational use.

## Future Roadmap

- Auth and role-based access control.
- Production queue workers for long training and bulk processing.
- Full live telemetry adapters.
- Richer frontend log viewer and model comparison page.
- Mission-specific calibration workflows.
- Expanded test coverage toward 90%+.
# Satellites
