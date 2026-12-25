"""SQLite persistence layer for NovelMaster."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.config import DB_PATH, default_settings


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Optional[Path] = None) -> None:
    conn = get_connection(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                current_step INTEGER NOT NULL DEFAULT 1,
                data_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS research_files (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                content_text TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_research_files_project
                ON research_files(project_id);
            """
        )
        conn.commit()
    finally:
        conn.close()


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = json.loads(json.dumps(base))
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k] = _deep_merge(merged[k], v)
        else:
            merged[k] = v
    return merged


def load_settings(db_path: Optional[Path] = None) -> dict[str, Any]:
    defaults = default_settings()
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT value_json FROM app_settings WHERE key = ?", ("studio",)
        ).fetchone()
        if not row:
            return defaults
        saved = json.loads(row["value_json"])
        return _deep_merge(defaults, saved)
    finally:
        conn.close()


def save_settings(settings: dict[str, Any], db_path: Optional[Path] = None) -> dict[str, Any]:
    now = _now_iso()
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO app_settings (key, value_json, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                value_json = excluded.value_json,
                updated_at = excluded.updated_at
            """,
            ("studio", json.dumps(settings, ensure_ascii=False), now),
        )
        conn.commit()
        return settings
    finally:
        conn.close()


def list_projects(db_path: Optional[Path] = None) -> list[dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT id, title, current_step, created_at, updated_at, data_json
            FROM projects
            ORDER BY updated_at DESC
            """
        ).fetchall()
        results = []
        for row in rows:
            data = json.loads(row["data_json"])
            results.append(
                {
                    "id": row["id"],
                    "title": row["title"],
                    "current_step": row["current_step"],
                    "output_modes": data.get("output_modes", ["novel", "comic_drama"]),
                    "literary_school_id": data.get("literary_school_id", "mckee_cinema"),
                    "logline": (data.get("selected_logline") or {}).get("logline", ""),
                    "scene_count": len(data.get("scene_cards", [])),
                    "character_count": len(data.get("characters", [])),
                    "created_at": row["created_at"],
                    "updated_at": row["updated_at"],
                }
            )
        return results
    finally:
        conn.close()


def load_project(project_id: str, db_path: Optional[Path] = None) -> Optional[dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT data_json FROM projects WHERE id = ?", (project_id,)
        ).fetchone()
        if not row:
            return None
        return json.loads(row["data_json"])
    finally:
        conn.close()


def save_project(project_data: dict[str, Any], db_path: Optional[Path] = None) -> dict[str, Any]:
    now = _now_iso()
    project_data["updated_at"] = now
    if not project_data.get("created_at"):
        project_data["created_at"] = now
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO projects (id, title, current_step, data_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                current_step = excluded.current_step,
                data_json = excluded.data_json,
                updated_at = excluded.updated_at
            """,
            (
                project_data["id"],
                project_data.get("title", "未命名企划"),
                int(project_data.get("current_step", 1)),
                json.dumps(project_data, ensure_ascii=False),
                project_data["created_at"],
                now,
            ),
        )
        conn.commit()
        return project_data
    finally:
        conn.close()


def delete_project(project_id: str, db_path: Optional[Path] = None) -> bool:
    conn = get_connection(db_path)
    try:
        conn.execute("DELETE FROM research_files WHERE project_id = ?", (project_id,))
        cur = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def save_research_file(
    file_id: str,
    project_id: str,
    filename: str,
    content_text: str,
    size_bytes: int,
    db_path: Optional[Path] = None,
) -> dict[str, Any]:
    now = _now_iso()
    conn = get_connection(db_path)
    try:
        conn.execute(
            """
            INSERT INTO research_files (id, project_id, filename, content_text, size_bytes, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (file_id, project_id, filename, content_text, size_bytes, now),
        )
        conn.commit()
        return {
            "id": file_id,
            "project_id": project_id,
            "filename": filename,
            "size_bytes": size_bytes,
            "char_count": len(content_text),
            "preview": content_text[:180],
            "created_at": now,
        }
    finally:
        conn.close()


def list_research_files(
    project_id: str, include_content: bool = False, db_path: Optional[Path] = None
) -> list[dict[str, Any]]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """
            SELECT id, project_id, filename, content_text, size_bytes, created_at
            FROM research_files
            WHERE project_id = ?
            ORDER BY created_at DESC
            """,
            (project_id,),
        ).fetchall()
        out = []
        for row in rows:
            item = {
                "id": row["id"],
                "project_id": row["project_id"],
                "filename": row["filename"],
                "size_bytes": row["size_bytes"],
                "char_count": len(row["content_text"]),
                "preview": row["content_text"][:180],
                "created_at": row["created_at"],
            }
            if include_content:
                item["content_text"] = row["content_text"]
            out.append(item)
        return out
    finally:
        conn.close()
