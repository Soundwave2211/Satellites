from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


def init_database(db_path: str | Path) -> None:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                filename TEXT NOT NULL,
                satellite_type TEXT NOT NULL,
                health_score INTEGER,
                error_detected INTEGER,
                likely_error_type TEXT,
                confidence REAL,
                uncertainty TEXT,
                payload_json TEXT NOT NULL
            )
            """
        )


def save_analysis(db_path: str | Path, filename: str, result: dict[str, Any]) -> int:
    init_database(db_path)
    with sqlite3.connect(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO analyses (
                filename, satellite_type, health_score, error_detected,
                likely_error_type, confidence, uncertainty, payload_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                filename,
                result.get("satellite_type", "unknown"),
                result.get("overall_health_score"),
                int(bool(result.get("error_detected"))),
                result.get("likely_error_type"),
                result.get("confidence"),
                result.get("uncertainty"),
                json.dumps(result, default=str),
            ),
        )
        return int(cursor.lastrowid)

