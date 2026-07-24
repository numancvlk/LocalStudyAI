from __future__ import annotations

import sqlite3
from typing import Any

from backend.database.connection import get_connection
from backend.database.repositories import statistics as stats_repo

def _row_to_course(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "created_at": row["created_at"],
    }


def list_courses() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, name, created_at FROM courses ORDER BY created_at DESC, id DESC"
        ).fetchall()
    return [_row_to_course(row) for row in rows]


def get_course(course_id: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, name, created_at FROM courses WHERE id = ?",
            (course_id,),
        ).fetchone()
    return _row_to_course(row) if row else None


def create_course(name: str) -> dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO courses (name) VALUES (?)",
            (name,),
        )
        course_id = int(cursor.lastrowid)
        stats_repo.ensure_statistics_row(course_id, conn)
        row = conn.execute(
            "SELECT id, name, created_at FROM courses WHERE id = ?",
            (course_id,),
        ).fetchone()
    assert row is not None
    return _row_to_course(row)


def update_course(course_id: int, name: str) -> dict[str, Any] | None:
    with get_connection() as conn:
        cursor = conn.execute(
            "UPDATE courses SET name = ? WHERE id = ?",
            (name, course_id),
        )
        if cursor.rowcount == 0:
            return None
        row = conn.execute(
            "SELECT id, name, created_at FROM courses WHERE id = ?",
            (course_id,),
        ).fetchone()
    return _row_to_course(row) if row else None


def delete_course(course_id: int) -> bool:
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM courses WHERE id = ?",
            (course_id,),
        )
        return cursor.rowcount > 0
