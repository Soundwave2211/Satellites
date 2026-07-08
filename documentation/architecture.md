# Architecture

SatLog Doctor is organized as a FastAPI backend, React frontend, SQLAlchemy storage layer, AI training/inference pipeline, report generator, and future streaming/plugin extension points.

```text
Frontend dashboard -> FastAPI API -> services -> database/files/models/reports
                                  -> AI inference/training
                                  -> config YAML + plugin interfaces
```

The backend keeps compatibility endpoints (`/train`, `/predict`) while newer production endpoints live under `/api/*`.
