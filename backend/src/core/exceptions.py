from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse


class SatLogError(Exception):
    status_code = 400
    code = "satlog_error"

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class InvalidFileError(SatLogError):
    code = "invalid_file"


class UnsupportedSourceError(SatLogError):
    code = "unsupported_source"


class DatasetProcessingError(SatLogError):
    code = "dataset_processing_error"


class ModelNotFoundError(SatLogError):
    status_code = 404
    code = "model_not_found"


class AnalysisError(SatLogError):
    code = "analysis_error"


class ReportGenerationError(SatLogError):
    code = "report_generation_error"


async def satlog_exception_handler(_: Request, exc: SatLogError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"error": exc.code, "detail": exc.message})

