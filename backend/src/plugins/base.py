from __future__ import annotations

from abc import ABC
from typing import Any, Protocol

import pandas as pd


class TelemetryParserPlugin(Protocol):
    name: str

    def can_parse(self, filename: str, content_type: str | None = None) -> bool:
        ...

    def parse(self, path: str) -> pd.DataFrame:
        ...


class SatelliteProfilePlugin(Protocol):
    name: str

    def profile(self) -> dict[str, Any]:
        ...


class ModelPlugin(Protocol):
    name: str

    def fit(self, frame: pd.DataFrame) -> Any:
        ...


class RecommendationPlugin(Protocol):
    name: str

    def recommendations(self, diagnosis: dict[str, Any]) -> list[str]:
        ...


class ReportTemplatePlugin(Protocol):
    name: str

    def render(self, result: dict[str, Any]) -> str:
        ...


class PluginBase(ABC):
    """Base class for optional user plugins.

    Drop plugin packages under the top-level `plugins/` directory. Production
    deployments can explicitly import and register trusted plugins from there.
    """

    name = "unnamed-plugin"
