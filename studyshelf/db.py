from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import sqlite_vec

from .settings import DB_PATH, EMBEDDING_DIM


def connect(path: str | Path | None = None) -> sqlite3.Connection:
    db_path = Path(path or DB_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.enable_load_extension(True)
    sqlite_vec.load(conn)
    conn.enable_load_extension(False)
    return conn


def init_db(path: str | Path | None = None) -> None:
    with connect(path) as conn:
        conn.executescript(
            f"""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                category TEXT NOT NULL,
                language TEXT NOT NULL,
                summary TEXT NOT NULL,
                embedding_json TEXT NOT NULL,
                embedding_model TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS books_fts
              USING fts5(title, author, summary, category);
            CREATE VIRTUAL TABLE IF NOT EXISTS book_vectors
              USING vec0(embedding float[{EMBEDDING_DIM}]);
            CREATE TABLE IF NOT EXISTS quizzes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                prompt_version TEXT NOT NULL,
                schema_version TEXT NOT NULL,
                model_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'validated_draft',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS quiz_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                quiz_id INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
                position INTEGER NOT NULL,
                prompt TEXT NOT NULL,
                choices_json TEXT NOT NULL,
                correct_choice_id TEXT NOT NULL,
                explanation TEXT NOT NULL,
                UNIQUE(quiz_id, position)
            );
            CREATE INDEX IF NOT EXISTS ix_books_category_language
              ON books(category, language);
            CREATE INDEX IF NOT EXISTS ix_quizzes_source_book
              ON quizzes(source_book_id);
            """
        )


def row_to_book(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "category": row["category"],
        "language": row["language"],
        "summary": row["summary"],
        "embedding_model": row["embedding_model"],
    }


def upsert_book(book: dict[str, Any], vector: list[float], model_id: str,
                path: str | Path | None = None) -> None:
    with connect(path) as conn:
        conn.execute(
            """INSERT INTO books(id,title,author,category,language,summary,embedding_json,embedding_model)
               VALUES(?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET title=excluded.title, author=excluded.author,
                 category=excluded.category, language=excluded.language, summary=excluded.summary,
                 embedding_json=excluded.embedding_json, embedding_model=excluded.embedding_model,
                 updated_at=CURRENT_TIMESTAMP""",
            (book["id"], book["title"], book["author"], book["category"], book["language"],
             book["summary"], json.dumps(vector), model_id),
        )
        conn.execute("DELETE FROM books_fts WHERE rowid=?", (book["id"],))
        conn.execute(
            "INSERT INTO books_fts(rowid,title,author,summary,category) VALUES(?,?,?,?,?)",
            (book["id"], book["title"], book["author"], book["summary"], book["category"]),
        )
        conn.execute("DELETE FROM book_vectors WHERE rowid=?", (book["id"],))
        conn.execute(
            "INSERT INTO book_vectors(rowid,embedding) VALUES(?,?)",
            (book["id"], json.dumps(vector)),
        )


def delete_book(book_id: int, path: str | Path | None = None) -> bool:
    with connect(path) as conn:
        exists = conn.execute("SELECT 1 FROM books WHERE id=?", (book_id,)).fetchone()
        if not exists:
            return False
        conn.execute("DELETE FROM books_fts WHERE rowid=?", (book_id,))
        conn.execute("DELETE FROM book_vectors WHERE rowid=?", (book_id,))
        conn.execute("DELETE FROM books WHERE id=?", (book_id,))
        return True
