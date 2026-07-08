# Training Guide

1. Place datasets in `data/raw` or import/process them through the Import Data page.
2. Run `POST /api/training/start` for a synchronous local run.
3. Run `POST /api/training/start-background` to queue a run through FastAPI background tasks.
4. Inspect `/api/training/runs`, `/api/models`, and `backend/saved_models`.

Training settings live in `config/model_defaults.yaml`.
