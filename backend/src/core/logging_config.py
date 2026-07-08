from __future__ import annotations

import logging
import time
import uuid
from pathlib import Path

from fastapi import Request


def configure_logging(level: str = "INFO", log_dir: str | Path = "backend/logs") -> None:
    Path(log_dir).mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(Path(log_dir) / "satlog-doctor.log")],
        force=True,
    )


async def request_logging_middleware(request: Request, call_next):
    logger = logging.getLogger("satlog_doctor.request")
    request_id = str(uuid.uuid4())
    start = time.perf_counter()
    try:
        response = await call_next(request)
        elapsed = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        logger.info("request_id=%s route=%s status=%s processing_ms=%s", request_id, request.url.path, response.status_code, elapsed)
        return response
    except Exception:
        elapsed = round((time.perf_counter() - start) * 1000, 2)
        logger.exception("request_id=%s route=%s status=error processing_ms=%s", request_id, request.url.path, elapsed)
        raise

