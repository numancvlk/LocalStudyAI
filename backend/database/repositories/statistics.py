from __future__ import annotations
import sqlite3
from datetime import date, timedelta
from typing import Any
from backend.database.connection import get_connection

HEATMAP_DAYS = 91
WEEKLY_DAYS = 7

def ensure_statistics_row(course_id: int, connection: sqlite3.Connection | None = None) -> None:
    if connection is not None:
        connection.execute(
            "INSERT OR IGNORE INTO course_statistics (course_id) VALUES (?)",
            (course_id,),
        )
        return

    with get_connection() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO course_statistics (course_id) VALUES (?)",
            (course_id,),
        )


def _today_str(connection: sqlite3.Connection) -> str:
    row = connection.execute("SELECT date('now', 'localtime')").fetchone()
    return str(row[0])


def _upsert_daily(
    connection: sqlite3.Connection,
    course_id: int,
    *,
    study_seconds: int = 0,
    quiz_correct: int = 0,
    quiz_incorrect: int = 0,
    activity_inc: int = 0,
) -> None:
    today = _today_str(connection)
    connection.execute(
        """
        INSERT INTO course_daily_stats (
            course_id, study_date, study_seconds,
            correct_answers, incorrect_answers, activity_count
        )
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(course_id, study_date) DO UPDATE SET
            study_seconds = study_seconds + excluded.study_seconds,
            correct_answers = correct_answers + excluded.correct_answers,
            incorrect_answers = incorrect_answers + excluded.incorrect_answers,
            activity_count = activity_count + excluded.activity_count
        """,
        (
            course_id,
            today,
            study_seconds,
            quiz_correct,
            quiz_incorrect,
            activity_inc,
        ),
    )


def _heatmap_level(row: sqlite3.Row | None) -> int:
    if row is None:
        return 0
    study_seconds = int(row["study_seconds"])
    correct = int(row["correct_answers"])
    incorrect = int(row["incorrect_answers"])
    activity = int(row["activity_count"])
    score = study_seconds // 60 + correct + incorrect + activity
    if score <= 0:
        return 0
    if score < 5:
        return 1
    if score < 15:
        return 2
    if score < 30:
        return 3
    return 4


def _date_range(end: date, days: int) -> list[str]:
    start = end - timedelta(days=days - 1)
    return [(start + timedelta(days=i)).isoformat() for i in range(days)]


def _load_daily_map(connection: sqlite3.Connection, course_id: int, start_date: str) -> dict[str, sqlite3.Row]:
    rows = connection.execute(
        """
        SELECT study_date, study_seconds, correct_answers, incorrect_answers, activity_count
        FROM course_daily_stats
        WHERE course_id = ? AND study_date >= ?
        ORDER BY study_date ASC
        """,
        (course_id, start_date),
    ).fetchall()
    return {str(row["study_date"]): row for row in rows}


def _compute_streak(active_dates: set[str], today: date) -> int:
    if not active_dates:
        return 0

    today_str = today.isoformat()
    yesterday_str = (today - timedelta(days=1)).isoformat()

    if today_str not in active_dates and yesterday_str not in active_dates:
        return 0

    cursor = today if today_str in active_dates else today - timedelta(days=1)
    streak = 0
    while cursor.isoformat() in active_dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def _build_time_series(course_id: int, connection: sqlite3.Connection) -> dict[str, Any]:
    today = date.today()
    heatmap_start = (today - timedelta(days=HEATMAP_DAYS - 1)).isoformat()
    daily_map = _load_daily_map(connection, course_id, heatmap_start)

    active_dates = {
        day
        for day, row in daily_map.items()
        if int(row["study_seconds"]) > 0
        or int(row["correct_answers"]) > 0
        or int(row["incorrect_answers"]) > 0
        or int(row["activity_count"]) > 0
    }

    weekly_study = []
    for day in _date_range(today, WEEKLY_DAYS):
        row = daily_map.get(day)
        weekly_study.append(
            {
                "date": day,
                "study_seconds": int(row["study_seconds"]) if row else 0,
            }
        )

    success_trend = []
    for day in _date_range(today, WEEKLY_DAYS):
        row = daily_map.get(day)
        if row is None:
            success_trend.append({"date": day, "success_percentage": None})
            continue
        correct = int(row["correct_answers"])
        incorrect = int(row["incorrect_answers"])
        total = correct + incorrect
        pct = round((correct / total) * 100, 1) if total > 0 else None
        success_trend.append({"date": day, "success_percentage": pct})

    heatmap = []
    for day in _date_range(today, HEATMAP_DAYS):
        heatmap.append(
            {
                "date": day,
                "level": _heatmap_level(daily_map.get(day)),
            }
        )

    return {
        "weekly_study": weekly_study,
        "success_trend": success_trend,
        "heatmap": heatmap,
        "streak_days": _compute_streak(active_dates, today),
    }


def touch_study(course_id: int) -> None:
    with get_connection() as conn:
        ensure_statistics_row(course_id, conn)
        conn.execute(
            """
            UPDATE course_statistics
            SET last_study_at = datetime('now', 'localtime')
            WHERE course_id = ?
            """,
            (course_id,),
        )
        _upsert_daily(conn, course_id, activity_inc=1)


def record_activity(
    course_id: int,
    *,
    study_seconds: int = 0,
    flashcard_studied: int = 0,
    quiz_correct: int = 0,
    quiz_incorrect: int = 0,
    quiz_completed: int = 0,
) -> None:
    has_delta = any(
        value > 0
        for value in (
            study_seconds,
            flashcard_studied,
            quiz_correct,
            quiz_incorrect,
            quiz_completed,
        )
    )
    if not has_delta:
        return

    with get_connection() as conn:
        ensure_statistics_row(course_id, conn)
        conn.execute(
            """
            UPDATE course_statistics
            SET
                total_study_seconds = total_study_seconds + ?,
                flashcards_studied = flashcards_studied + ?,
                correct_answers = correct_answers + ?,
                incorrect_answers = incorrect_answers + ?,
                quizzes_completed = quizzes_completed + ?,
                last_study_at = datetime('now', 'localtime')
            WHERE course_id = ?
            """,
            (
                study_seconds,
                flashcard_studied,
                quiz_correct,
                quiz_incorrect,
                quiz_completed,
                course_id,
            ),
        )
        _upsert_daily(
            conn,
            course_id,
            study_seconds=study_seconds,
            quiz_correct=quiz_correct,
            quiz_incorrect=quiz_incorrect,
            activity_inc=1,
        )


def get_statistics(course_id: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        course_exists = conn.execute(
            "SELECT 1 FROM courses WHERE id = ?",
            (course_id,),
        ).fetchone()
        if course_exists is None:
            return None

        ensure_statistics_row(course_id, conn)
        row = conn.execute(
            """
            SELECT
                cs.course_id,
                cs.total_study_seconds,
                cs.last_study_at,
                cs.quizzes_completed,
                cs.flashcards_studied,
                cs.correct_answers,
                cs.incorrect_answers,
                (
                    SELECT COUNT(*)
                    FROM documents d
                    WHERE d.course_id = cs.course_id
                ) AS document_count,
                (
                    SELECT COUNT(*)
                    FROM flashcard_sets fs
                    WHERE fs.course_id = cs.course_id
                ) AS flashcard_count,
                (
                    SELECT COUNT(*)
                    FROM quizzes q
                    WHERE q.course_id = cs.course_id
                ) AS quiz_count,
                (
                    SELECT COUNT(*)
                    FROM summaries sm
                    WHERE sm.course_id = cs.course_id
                ) AS summary_count,
                (
                    SELECT COUNT(*)
                    FROM chat_messages m
                    WHERE m.course_id = cs.course_id AND m.role = 'user'
                ) AS questions_asked
            FROM course_statistics cs
            WHERE cs.course_id = ?
            """,
            (course_id,),
        ).fetchone()

        if row is None:
            return None

        series = _build_time_series(course_id, conn)

    correct = int(row["correct_answers"])
    incorrect = int(row["incorrect_answers"])
    total_answers = correct + incorrect
    success_percentage = (
        round((correct / total_answers) * 100, 1) if total_answers > 0 else None
    )

    return {
        "course_id": int(row["course_id"]),
        "total_study_seconds": int(row["total_study_seconds"]),
        "last_study_at": row["last_study_at"],
        "document_count": int(row["document_count"]),
        "flashcard_count": int(row["flashcard_count"]),
        "quiz_count": int(row["quiz_count"]),
        "summary_count": int(row["summary_count"]),
        "questions_asked": int(row["questions_asked"]),
        "quizzes_completed": int(row["quizzes_completed"]),
        "flashcards_studied": int(row["flashcards_studied"]),
        "correct_answers": correct,
        "incorrect_answers": incorrect,
        "success_percentage": success_percentage,
        "streak_days": series["streak_days"],
        "weekly_study": series["weekly_study"],
        "success_trend": series["success_trend"],
        "heatmap": series["heatmap"],
    }
