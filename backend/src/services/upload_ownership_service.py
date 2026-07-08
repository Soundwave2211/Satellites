from __future__ import annotations

import json
from pathlib import Path

from backend.src.core.users import safe_user_key


OWNERSHIP_FILE = Path("backend/data/uploads/upload_ownership.json")


def _read_map() -> dict[str, str]:
    if not OWNERSHIP_FILE.exists():
        return {}
    try:
        return json.loads(OWNERSHIP_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _write_map(data: dict[str, str]) -> None:
    OWNERSHIP_FILE.parent.mkdir(parents=True, exist_ok=True)
    OWNERSHIP_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def record_upload_owner(upload_id: int, user_key: str) -> None:
    data = _read_map()
    data[str(upload_id)] = safe_user_key(user_key)
    _write_map(data)


def upload_owner(upload_id: int) -> str | None:
    return _read_map().get(str(upload_id))


def upload_ids_for_user(user_key: str) -> set[int]:
    owner = safe_user_key(user_key)
    return {int(upload_id) for upload_id, value in _read_map().items() if value == owner}
