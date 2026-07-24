from __future__ import annotations

import json
import sqlite3
from typing import Any

from backend.database.connection import get_connection

def _parse_sources(raw: str | None) -> list[dict[str, Any]]:
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if not isinstance(data, list):
        return []
    return data


def _row_to_message(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "course_id": row["course_id"],
        "role": row["role"],
        "content": row["content"],
        "sources": _parse_sources(row["sources_json"]),
        "created_at": row["created_at"],
    }


def list_messages(course_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, course_id, role, content, sources_json, created_at
            FROM chat_messages
            WHERE course_id = ?
            ORDER BY id ASC
            """,
            (course_id,),
        ).fetchall()
    return [_row_to_message(row) for row in rows]


def add_message(
    course_id: int,
    role: str,
    content: str,
    sources: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    sources_json = json.dumps(sources or [], ensure_ascii=False)
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO chat_messages (course_id, role, content, sources_json)
            VALUES (?, ?, ?, ?)
            """,
            (course_id, role, content, sources_json),
        )
        message_id = int(cursor.lastrowid)
        row = conn.execute(
            """
            SELECT id, course_id, role, content, sources_json, created_at
            FROM chat_messages
            WHERE id = ?
            """,
            (message_id,),
        ).fetchone()
    assert row is not None
    return _row_to_message(row)


def delete_messages(course_id: int) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM chat_messages WHERE course_id = ?",
            (course_id,),
        )
        return int(cursor.rowcount or 0)
