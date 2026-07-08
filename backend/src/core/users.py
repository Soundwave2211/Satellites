from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from fastapi import Header, HTTPException

from backend.src.core.config import get_settings


def safe_user_key(user_id: Optional[str]) -> str:
    raw = (user_id or "local-user").strip() or "local-user"
    return re.sub(r"[^a-zA-Z0-9_.-]+", "_", raw)[:80]


def user_model_dir(user_key: str) -> Path:
    path = get_settings().local_model_root / safe_user_key(user_key)
    path.mkdir(parents=True, exist_ok=True)
    return path


def user_training_dir(user_key: str) -> Path:
    path = get_settings().data_dir / "user_training" / safe_user_key(user_key)
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_user_key(x_user_id: Optional[str] = Header(default=None, alias="X-User-ID")) -> str:
    return safe_user_key(x_user_id)


def require_admin(x_admin_token: Optional[str] = Header(default=None, alias="X-Admin-Token")) -> None:
    token = get_settings().admin_api_token
    if not token or x_admin_token != token:
        raise HTTPException(
            status_code=403,
            detail="Global model operations are disabled for regular users. Use user-local training or configure an admin token.",
        )
