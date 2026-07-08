from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml


CONFIG_DIR = Path("config")


def _read_yaml(name: str) -> dict[str, Any]:
    path = CONFIG_DIR / name
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


@lru_cache
def load_yaml_config(name: str) -> dict[str, Any]:
    return _read_yaml(name)


def telemetry_aliases() -> dict[str, list[str]]:
    aliases = load_yaml_config("telemetry_mapping.yaml").get("aliases", {})
    return {str(key): [str(item) for item in value] for key, value in aliases.items()}


def satellite_profiles() -> dict[str, Any]:
    return load_yaml_config("subsystems.yaml").get("profiles", {})


def recommendation_rules() -> dict[str, list[str]]:
    config = load_yaml_config("recommendations.yaml")
    return {str(key): [str(item) for item in value] for key, value in config.items()}


def severity_config() -> dict[str, Any]:
    return load_yaml_config("severity.yaml")


def model_defaults() -> dict[str, Any]:
    return load_yaml_config("model_defaults.yaml")
