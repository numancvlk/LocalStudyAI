from __future__ import annotations
import sqlite3
from typing import Any
from backend.database.connection import get_connection

def _row_to_document(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "course_id": row["course_id"],
        "filename": row["filename"],
        "stored_path": row["stored_path"],
        "page_count": row["page_count"],
        "status": row["status"],
        "created_at": row["created_at"],
    }


def list_documents(course_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, course_id, filename, stored_path, page_count, status, created_at
            FROM documents
            WHERE course_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (course_id,),
        ).fetchall()
    return [_row_to_document(row) for row in rows]


def get_document(course_id: int, document_id: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, course_id, filename, stored_path, page_count, status, created_at
            FROM documents
            WHERE id = ? AND course_id = ?
            """,
            (document_id, course_id),
        ).fetchone()
    return _row_to_document(row) if row else None


def create_document(
    course_id: int,
    filename: str,
    stored_path: str,
    status: str = "pending",
    page_count: int | None = None,
) -> dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO documents (course_id, filename, stored_path, page_count, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (course_id, filename, stored_path, page_count, status),
        )
        document_id = int(cursor.lastrowid)
        row = conn.execute(
            """
            SELECT id, course_id, filename, stored_path, page_count, status, created_at
            FROM documents
            WHERE id = ?
            """,
            (document_id,),
        ).fetchone()
    assert row is not None
    return _row_to_document(row)


def update_document(
    course_id: int,
    document_id: int,
    *,
    status: str | None = None,
    page_count: int | None = None,
) -> dict[str, Any] | None:
    current = get_document(course_id, document_id)
    if current is None:
        return None

    next_status = status if status is not None else current["status"]
    next_pages = page_count if page_count is not None else current["page_count"]

    with get_connection() as conn:
        conn.execute(
            """
            UPDATE documents
            SET status = ?, page_count = ?
            WHERE id = ? AND course_id = ?
            """,
            (next_status, next_pages, document_id, course_id),
        )
        row = conn.execute(
            """
            SELECT id, course_id, filename, stored_path, page_count, status, created_at
            FROM documents
            WHERE id = ? AND course_id = ?
            """,
            (document_id, course_id),
        ).fetchone()
    return _row_to_document(row) if row else None


def delete_document(course_id: int, document_id: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, course_id, filename, stored_path, page_count, status, created_at
            FROM documents
            WHERE id = ? AND course_id = ?
            """,
            (document_id, course_id),
        ).fetchone()
        if row is None:
            return None
        document = _row_to_document(row)
        conn.execute(
            "DELETE FROM documents WHERE id = ? AND course_id = ?",
            (document_id, course_id),
        )
    return document
