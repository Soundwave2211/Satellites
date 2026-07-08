# Deployment Guide

Local:

```bash
uvicorn backend.app:app --reload
cd frontend && npm run dev
```

Docker Compose:

```bash
docker compose up --build
```

For production, set `DATABASE_URL`, review upload limits, put the API behind a real reverse proxy/rate limiter, and calibrate thresholds with mission-specific data.
