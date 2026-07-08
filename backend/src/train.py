from __future__ import annotations

from pathlib import Path
from typing import Dict

from .ai.training.trainer import AITrainer


def train_models(raw_dir: str | Path, saved_dir: str | Path, processed_dir: str | Path | None = None) -> Dict:
    return AITrainer().train(raw_dir, saved_dir, processed_dir)

