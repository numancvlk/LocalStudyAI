from __future__ import annotations
import sqlite3
from backend.database.connection import connect, get_db_path

TABLES_SQL = """
CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    settings_json TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    filename TEXT NOT NULL,
    stored_path TEXT NOT NULL,
    page_count INTEGER,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    sources_json TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS flashcard_sets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS flashcards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    set_id INTEGER,
    front TEXT NOT NULL,
    back TEXT NOT NULL,
    source_ref TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
    FOREIGN KEY (set_id) REFERENCES flashcard_sets(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS quizzes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS quiz_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    quiz_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    question TEXT NOT NULL,
    options_json TEXT NOT NULL,
    correct_index INTEGER NOT NULL,
    explanation TEXT NOT NULL,
    source_ref TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS course_statistics (
    course_id INTEGER PRIMARY KEY,
    total_study_seconds INTEGER NOT NULL DEFAULT 0,
    last_study_at TEXT,
    quizzes_completed INTEGER NOT NULL DEFAULT 0,
    flashcards_studied INTEGER NOT NULL DEFAULT 0,
    correct_answers INTEGER NOT NULL DEFAULT 0,
    incorrect_answers INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS course_daily_stats (
    course_id INTEGER NOT NULL,
    study_date TEXT NOT NULL,
    study_seconds INTEGER NOT NULL DEFAULT 0,
    correct_answers INTEGER NOT NULL DEFAULT 0,
    incorrect_answers INTEGER NOT NULL DEFAULT 0,
    activity_count INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (course_id, study_date),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS summaries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    length TEXT NOT NULL DEFAULT 'medium',
    sections_json TEXT NOT NULL,
    document_names_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
);
"""

INDEXES_SQL = """
CREATE INDEX IF NOT EXISTS idx_documents_course_id
    ON documents(course_id);

CREATE INDEX IF NOT EXISTS idx_chat_messages_course_id
    ON chat_messages(course_id);

CREATE INDEX IF NOT EXISTS idx_flashcard_sets_course_id
    ON flashcard_sets(course_id);

CREATE INDEX IF NOT EXISTS idx_flashcards_course_id
    ON flashcards(course_id);

CREATE INDEX IF NOT EXISTS idx_flashcards_set_id
    ON flashcards(set_id);

CREATE INDEX IF NOT EXISTS idx_quizzes_course_id
    ON quizzes(course_id);

CREATE INDEX IF NOT EXISTS idx_quiz_questions_quiz_id
    ON quiz_questions(quiz_id);

CREATE INDEX IF NOT EXISTS idx_quiz_questions_course_id
    ON quiz_questions(course_id);

CREATE INDEX IF NOT EXISTS idx_course_daily_stats_course_id
    ON course_daily_stats(course_id);

CREATE INDEX IF NOT EXISTS idx_summaries_course_id
    ON summaries(course_id);
"""


def _migrate_course_statistics(connection: sqlite3.Connection) -> None:
    tables = {
        row["name"]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    if "course_statistics" not in tables or "courses" not in tables:
        return

    connection.execute(
        """
        INSERT OR IGNORE INTO course_statistics (course_id)
        SELECT id FROM courses
        """
    )


def _table_columns(connection: sqlite3.Connection, table: str) -> set[str]:
    rows = connection.execute(f"PRAGMA table_info({table})").fetchall()
    return {row["name"] for row in rows}


def _migrate_flashcard_sets(connection: sqlite3.Connection) -> None:
    tables = {
        row["name"]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    if "flashcards" not in tables:
        return

    columns = _table_columns(connection, "flashcards")
    if "set_id" not in columns:
        connection.execute("ALTER TABLE flashcards ADD COLUMN set_id INTEGER")

    new_rows = connection.execute(
        """
        SELECT DISTINCT course_id
        FROM flashcards
        WHERE set_id IS NULL
        """
    ).fetchall()

    for row in new_rows:
        course_id = int(row["course_id"])
        cursor = connection.execute(
            """
            INSERT INTO flashcard_sets (course_id, title)
            VALUES (?, ?)
            """,
            (course_id, "Eski Flashcardlar"),
        )
        set_id = int(cursor.lastrowid)
        connection.execute(
            """
            UPDATE flashcards
            SET set_id = ?
            WHERE course_id = ? AND set_id IS NULL
            """,
            (set_id, course_id),
        )


def init_database(connection: sqlite3.Connection | None = None) -> None:
    owns_connection = connection is None
    conn = connection or connect()

    try:
        conn.executescript(TABLES_SQL)
        _migrate_flashcard_sets(conn)
        _migrate_course_statistics(conn)
        conn.executescript(INDEXES_SQL)
        if owns_connection:
            conn.commit()
    finally:
        if owns_connection:
            conn.close()


def ensure_database() -> None:
    get_db_path().parent.mkdir(parents=True, exist_ok=True)
    init_database()
