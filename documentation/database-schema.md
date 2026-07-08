# Database Schema

SQLAlchemy models are defined in `backend/src/db/models.py`.

Core tables:

- `uploaded_files`
- `dataset_sources`
- `processed_datasets`
- `training_runs`
- `model_versions`
- `analysis_runs`
- `detected_anomalies`
- `reports`
- `system_logs`

SQLite is used locally by default. Set `DATABASE_URL` for Postgres-compatible deployments.
