from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


PLUGIN_DIR = Path("plugins")


@dataclass
class PluginRegistry:
    telemetry_parsers: list[Any] = field(default_factory=list)
    satellite_profiles: list[Any] = field(default_factory=list)
    models: list[Any] = field(default_factory=list)
    recommendation_rules: list[Any] = field(default_factory=list)
    report_templates: list[Any] = field(default_factory=list)

    def summary(self) -> dict[str, Any]:
        return {
            "plugin_dir": str(PLUGIN_DIR),
            "telemetry_parsers": [getattr(item, "name", item.__class__.__name__) for item in self.telemetry_parsers],
            "satellite_profiles": [getattr(item, "name", item.__class__.__name__) for item in self.satellite_profiles],
            "models": [getattr(item, "name", item.__class__.__name__) for item in self.models],
            "recommendation_rules": [getattr(item, "name", item.__class__.__name__) for item in self.recommendation_rules],
            "report_templates": [getattr(item, "name", item.__class__.__name__) for item in self.report_templates],
        }


registry = PluginRegistry()


def list_available_plugin_files() -> list[dict[str, str]]:
    PLUGIN_DIR.mkdir(parents=True, exist_ok=True)
    return [{"name": path.name, "path": str(path)} for path in sorted(PLUGIN_DIR.glob("*")) if path.name != "__pycache__"]
