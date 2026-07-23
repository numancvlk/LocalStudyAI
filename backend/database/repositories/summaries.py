from __future__ import annotations
import json
import sqlite3
from typing import Any
from backend.database.connection import get_connection

def _parse_json_list(raw: str | None) -> list[Any]:
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def _row_to_list_item(row: sqlite3.Row) -> dict[str, Any]:
    sections = _parse_json_list(row["sections_json"])
    document_names = _parse_json_list(row["document_names_json"])
    return {
        "id": row["id"],
        "course_id": row["course_id"],
        "title": row["title"],
        "length": row["length"],
        "created_at": row["created_at"],
        "section_count": len(sections),
        "document_names": [str(name) for name in document_names if str(name).strip()],
    }


def list_summaries(course_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, course_id, title, length, sections_json,
                   document_names_json, created_at
            FROM summaries
            WHERE course_id = ?
            ORDER BY id DESC
            """,
            (course_id,),
        ).fetchall()
    return [_row_to_list_item(row) for row in rows]


def get_summary(course_id: int, summary_id: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, course_id, title, length, sections_json,
                   document_names_json, created_at
            FROM summaries
            WHERE id = ? AND course_id = ?
            """,
            (summary_id, course_id),
        ).fetchone()
    if row is None:
        return None

    result = _row_to_list_item(row)
    sections_raw = _parse_json_list(row["sections_json"])
    sections: list[dict[str, Any]] = []
    for item in sections_raw:
        if not isinstance(item, dict):
            continue
        text = str(item.get("text") or "").strip()
        if not text:
            continue
        sections.append(
            {
                "heading": str(item.get("heading") or "").strip(),
                "text": text,
                "source_ref": (str(item.get("source_ref") or "").strip() or None),
                "filename": (str(item.get("filename") or "").strip() or None),
            }
        )
    result["sections"] = sections
    result["section_count"] = len(sections)
    return result


def create_summary(
    course_id: int,
    title: str,
    length: str,
    sections: list[dict[str, Any]],
    document_names: list[str],
) -> dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO summaries (
                course_id, title, length, sections_json, document_names_json
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                course_id,
                title,
                length,
                json.dumps(sections, ensure_ascii=False),
                json.dumps(document_names, ensure_ascii=False),
            ),
        )
        summary_id = int(cursor.lastrowid)

    created = get_summary(course_id, summary_id)
    assert created is not None
    return created


def delete_summary(course_id: int, summary_id: int) -> bool:
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM summaries WHERE id = ? AND course_id = ?",
            (summary_id, course_id),
        )
        return cursor.rowcount > 0
