from __future__ import annotations
import sqlite3
from typing import Any
from backend.database.connection import get_connection

def _row_to_card(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "course_id": row["course_id"],
        "set_id": row["set_id"],
        "front": row["front"],
        "back": row["back"],
        "source_ref": row["source_ref"],
        "created_at": row["created_at"],
    }


def _row_to_set_summary(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "course_id": row["course_id"],
        "title": row["title"],
        "created_at": row["created_at"],
        "card_count": int(row["card_count"] or 0),
    }


def list_sets(course_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                s.id,
                s.course_id,
                s.title,
                s.created_at,
                COUNT(c.id) AS card_count
            FROM flashcard_sets s
            LEFT JOIN flashcards c ON c.set_id = s.id
            WHERE s.course_id = ?
            GROUP BY s.id
            ORDER BY s.id DESC
            """,
            (course_id,),
        ).fetchall()
    return [_row_to_set_summary(row) for row in rows]


def get_set(course_id: int, set_id: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT
                s.id,
                s.course_id,
                s.title,
                s.created_at,
                COUNT(c.id) AS card_count
            FROM flashcard_sets s
            LEFT JOIN flashcards c ON c.set_id = s.id
            WHERE s.id = ? AND s.course_id = ?
            GROUP BY s.id
            """,
            (set_id, course_id),
        ).fetchone()
        if row is None:
            return None

        cards = conn.execute(
            """
            SELECT id, course_id, set_id, front, back, source_ref, created_at
            FROM flashcards
            WHERE set_id = ? AND course_id = ?
            ORDER BY id ASC
            """,
            (set_id, course_id),
        ).fetchall()

    result = _row_to_set_summary(row)
    result["cards"] = [_row_to_card(card) for card in cards]
    return result


def create_set_with_cards(
    course_id: int,
    title: str,
    cards: list[dict[str, Any]],
) -> dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO flashcard_sets (course_id, title) VALUES (?, ?)",
            (course_id, title),
        )
        set_id = int(cursor.lastrowid)

        for item in cards:
            conn.execute(
                """
                INSERT INTO flashcards (course_id, set_id, front, back, source_ref)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    course_id,
                    set_id,
                    item["front"],
                    item["back"],
                    item.get("source_ref"),
                ),
            )

    created = get_set(course_id, set_id)
    assert created is not None
    return created


def delete_set(course_id: int, set_id: int) -> bool:
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM flashcard_sets WHERE id = ? AND course_id = ?",
            (set_id, course_id),
        )
        return cursor.rowcount > 0


def delete_card(course_id: int, card_id: int) -> bool:
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM flashcards WHERE id = ? AND course_id = ?",
            (card_id, course_id),
        )
        return cursor.rowcount > 0
