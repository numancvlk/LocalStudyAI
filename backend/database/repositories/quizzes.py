from __future__ import annotations
import json
import sqlite3
from typing import Any
from backend.database.connection import get_connection

def _parse_options(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if not isinstance(data, list):
        return []
    return [str(item) for item in data]


def _row_to_question(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "quiz_id": row["quiz_id"],
        "course_id": row["course_id"],
        "question": row["question"],
        "options": _parse_options(row["options_json"]),
        "correct_index": row["correct_index"],
        "explanation": row["explanation"],
        "source_ref": row["source_ref"],
        "sort_order": row["sort_order"],
    }


def _row_to_quiz_summary(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "course_id": row["course_id"],
        "title": row["title"],
        "created_at": row["created_at"],
        "question_count": int(row["question_count"] or 0),
    }


def list_quizzes(course_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                q.id,
                q.course_id,
                q.title,
                q.created_at,
                COUNT(qq.id) AS question_count
            FROM quizzes q
            LEFT JOIN quiz_questions qq ON qq.quiz_id = q.id
            WHERE q.course_id = ?
            GROUP BY q.id
            ORDER BY q.id DESC
            """,
            (course_id,),
        ).fetchall()
    return [_row_to_quiz_summary(row) for row in rows]


def get_quiz(course_id: int, quiz_id: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT
                q.id,
                q.course_id,
                q.title,
                q.created_at,
                COUNT(qq.id) AS question_count
            FROM quizzes q
            LEFT JOIN quiz_questions qq ON qq.quiz_id = q.id
            WHERE q.id = ? AND q.course_id = ?
            GROUP BY q.id
            """,
            (quiz_id, course_id),
        ).fetchone()
        if row is None:
            return None
        q_rows = conn.execute(
            """
            SELECT id, quiz_id, course_id, question, options_json,
                   correct_index, explanation, source_ref, sort_order
            FROM quiz_questions
            WHERE quiz_id = ? AND course_id = ?
            ORDER BY sort_order ASC, id ASC
            """,
            (quiz_id, course_id),
        ).fetchall()

    result = _row_to_quiz_summary(row)
    result["questions"] = [_row_to_question(q) for q in q_rows]
    return result


def create_quiz_with_questions(
    course_id: int,
    title: str,
    questions: list[dict[str, Any]],
) -> dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO quizzes (course_id, title) VALUES (?, ?)",
            (course_id, title),
        )
        quiz_id = int(cursor.lastrowid)

        for index, item in enumerate(questions):
            conn.execute(
                """
                INSERT INTO quiz_questions (
                    quiz_id, course_id, question, options_json,
                    correct_index, explanation, source_ref, sort_order
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    quiz_id,
                    course_id,
                    item["question"],
                    json.dumps(item["options"], ensure_ascii=False),
                    int(item["correct_index"]),
                    item["explanation"],
                    item.get("source_ref"),
                    index,
                ),
            )

    created = get_quiz(course_id, quiz_id)
    assert created is not None
    return created


def delete_quiz(course_id: int, quiz_id: int) -> bool:
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM quizzes WHERE id = ? AND course_id = ?",
            (quiz_id, course_id),
        )
        return cursor.rowcount > 0
