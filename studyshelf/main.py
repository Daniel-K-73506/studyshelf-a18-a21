from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from .db import connect, delete_book, init_db, row_to_book, upsert_book
from .embeddings import book_text, encode_many
from .quiz import (CATEGORIES, MODEL_ID, PROMPT_VERSION, SCHEMA_VERSION,
                   QuizValidationError, generate_quiz, validate_quiz)
from .search import search_books
from .settings import BOOKS_FILE, EMBEDDING_MODEL, LLM_MODEL_DIR

logger = logging.getLogger("studyshelf")


def seed_if_empty() -> None:
    with connect() as conn:
        count = conn.execute("SELECT count(*) FROM books").fetchone()[0]
    if count:
        return
    books = json.loads(BOOKS_FILE.read_text(encoding="utf-8"))
    vectors = encode_many(book_text(book) for book in books)
    for book, vector in zip(books, vectors, strict=True):
        upsert_book(book, vector, EMBEDDING_MODEL)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    seed_if_empty()
    yield


app = FastAPI(title="StudyShelf", version="0.1.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(BOOKS_FILE.parent.parent / "studyshelf" / "static")), name="static")


class BookInput(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    author: str = Field(min_length=2, max_length=100)
    category: str = Field(min_length=2, max_length=40)
    language: str = Field(min_length=2, max_length=40)
    summary: str = Field(min_length=30, max_length=1200)
    id: int | None = Field(default=None, ge=1)

    @field_validator("title", "author", "category", "language", "summary")
    @classmethod
    def trim_text(cls, value: str) -> str:
        return value.strip()


class BookPatch(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    author: str | None = Field(default=None, min_length=2, max_length=100)
    category: str | None = Field(default=None, min_length=2, max_length=40)
    language: str | None = Field(default=None, min_length=2, max_length=40)
    summary: str | None = Field(default=None, min_length=30, max_length=1200)


class SearchInput(BaseModel):
    query: str = Field(min_length=2, max_length=300)
    mode: Literal["keyword", "semantic", "hybrid"] = "semantic"
    category: str | None = None
    language: str | None = None
    top_k: int = Field(default=5, ge=1, le=20)

    @field_validator("query")
    @classmethod
    def trim_query(cls, value: str) -> str:
        return value.strip()


class QuizInput(BaseModel):
    count: int = Field(default=3, ge=1, le=5)
    category: str

    @field_validator("category")
    @classmethod
    def valid_category(cls, value: str) -> str:
        if value not in CATEGORIES:
            raise ValueError(f"category must be one of: {', '.join(CATEGORIES)}")
        return value


class QuizEdit(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    category: str
    questions: list[dict]


def _book(book_id: int) -> dict:
    with connect() as conn:
        row = conn.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Book not found")
    return row_to_book(row)


def _quiz(quiz_id: int) -> dict:
    with connect() as conn:
        row = conn.execute("SELECT * FROM quizzes WHERE id=?", (quiz_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Quiz not found")
        questions = conn.execute(
            "SELECT prompt,choices_json,correct_choice_id,explanation FROM quiz_questions WHERE quiz_id=? ORDER BY position",
            (quiz_id,),
        ).fetchall()
        book = conn.execute("SELECT title FROM books WHERE id=?", (row["source_book_id"],)).fetchone()
    return {
        "id": row["id"], "sourceBookId": row["source_book_id"],
        "sourceBookTitle": book["title"] if book else "Deleted book",
        "title": row["title"], "category": row["category"], "status": row["status"],
        "promptVersion": row["prompt_version"], "schemaVersion": row["schema_version"],
        "modelId": row["model_id"],
        "questions": [{"prompt": q["prompt"], "choices": json.loads(q["choices_json"]),
                        "correctChoiceId": q["correct_choice_id"], "explanation": q["explanation"]}
                       for q in questions],
    }


def _save_quiz(book_id: int, value: dict) -> int:
    with connect() as conn:
        cursor = conn.execute(
            "INSERT INTO quizzes(source_book_id,title,category,prompt_version,schema_version,model_id) VALUES(?,?,?,?,?,?)",
            (book_id, value["title"], value["category"], PROMPT_VERSION, SCHEMA_VERSION, MODEL_ID),
        )
        quiz_id = int(cursor.lastrowid)
        conn.executemany(
            "INSERT INTO quiz_questions(quiz_id,position,prompt,choices_json,correct_choice_id,explanation) VALUES(?,?,?,?,?,?)",
            [(quiz_id, index, q["prompt"], json.dumps(q["choices"]), q["correctChoiceId"], q["explanation"])
             for index, q in enumerate(value["questions"], start=1)],
        )
    return quiz_id


@app.get("/")
def home():
    return FileResponse(BOOKS_FILE.parent.parent / "studyshelf" / "static" / "index.html")


@app.get("/api/health")
def health():
    with connect() as conn:
        books = conn.execute("SELECT count(*) FROM books").fetchone()[0]
        quizzes = conn.execute("SELECT count(*) FROM quizzes").fetchone()[0]
    return {"status": "ok", "books": books, "quizzes": quizzes,
            "embeddingModel": EMBEDDING_MODEL, "quizModelReady": (LLM_MODEL_DIR / "genai_config.json").exists()}


@app.get("/api/books")
def list_books(category: str | None = None, language: str | None = None):
    sql = "SELECT * FROM books WHERE 1=1"
    params: list[str] = []
    if category:
        sql += " AND category=?"; params.append(category)
    if language:
        sql += " AND language=?"; params.append(language)
    sql += " ORDER BY title"
    with connect() as conn:
        return [row_to_book(row) for row in conn.execute(sql, params).fetchall()]


@app.get("/api/books/{book_id}")
def get_book(book_id: int):
    return _book(book_id)


@app.post("/api/books", status_code=201)
def create_book(value: BookInput):
    data = value.model_dump()
    with connect() as conn:
        if data["id"] is None:
            data["id"] = int(conn.execute("SELECT COALESCE(max(id),0)+1 FROM books").fetchone()[0])
        if conn.execute("SELECT 1 FROM books WHERE id=?", (data["id"],)).fetchone():
            raise HTTPException(409, "Book ID already exists")
    vector = encode_many([book_text(data)])[0]
    upsert_book(data, vector, EMBEDDING_MODEL)
    return _book(data["id"])


@app.put("/api/books/{book_id}")
def update_book(book_id: int, patch: BookPatch):
    current = _book(book_id)
    data = {**current, **patch.model_dump(exclude_unset=True)}
    vector = encode_many([book_text(data)])[0]
    upsert_book(data, vector, EMBEDDING_MODEL)
    return _book(book_id)


@app.delete("/api/books/{book_id}", status_code=204)
def remove_book(book_id: int):
    if not delete_book(book_id):
        raise HTTPException(404, "Book not found")


@app.post("/api/search")
def search(value: SearchInput):
    try:
        results = search_books(value.query, value.mode, value.category, value.language, value.top_k)
    except Exception as error:
        raise HTTPException(503, f"Search is unavailable: {type(error).__name__}") from error
    return {"query": value.query, "mode": value.mode, "count": len(results), "items": results}


@app.post("/api/books/{book_id}/quizzes", status_code=201)
def create_quiz(book_id: int, value: QuizInput):
    book = _book(book_id)
    try:
        quiz_value, _raw = generate_quiz(book, value.count, value.category)
        # The source record ID is bound by the server, not trusted from model output.
        quiz_id = _save_quiz(book_id, quiz_value)
    except FileNotFoundError as error:
        raise HTTPException(503, str(error)) from error
    except QuizValidationError as error:
        raise HTTPException(502, f"Generated draft failed validation and was not saved: {error}") from error
    except Exception as error:
        logger.exception("Local quiz generation failed")
        raise HTTPException(502, f"Quiz generation failed; no draft was saved ({type(error).__name__})") from error
    return _quiz(quiz_id)


@app.get("/api/quizzes")
def list_quizzes():
    with connect() as conn:
        ids = [row[0] for row in conn.execute("SELECT id FROM quizzes ORDER BY created_at DESC").fetchall()]
    return [_quiz(quiz_id) for quiz_id in ids]


@app.get("/api/quizzes/{quiz_id}")
def get_quiz(quiz_id: int):
    return _quiz(quiz_id)


@app.put("/api/quizzes/{quiz_id}")
def update_quiz(quiz_id: int, value: QuizEdit):
    existing = _quiz(quiz_id)
    draft = {"title": value.title, "category": value.category, "questions": value.questions}
    try:
        validate_quiz(draft, len(existing["questions"]), existing["category"])
    except Exception as error:
        raise HTTPException(422, f"Edited quiz failed validation: {error}") from error
    with connect() as conn:
        conn.execute("UPDATE quizzes SET title=? WHERE id=?", (draft["title"], quiz_id))
        conn.execute("DELETE FROM quiz_questions WHERE quiz_id=?", (quiz_id,))
        conn.executemany(
            "INSERT INTO quiz_questions(quiz_id,position,prompt,choices_json,correct_choice_id,explanation) VALUES(?,?,?,?,?,?)",
            [(quiz_id, index, q["prompt"], json.dumps(q["choices"]), q["correctChoiceId"], q["explanation"])
             for index, q in enumerate(draft["questions"], start=1)],
        )
    return _quiz(quiz_id)


@app.delete("/api/quizzes/{quiz_id}", status_code=204)
def remove_quiz(quiz_id: int):
    with connect() as conn:
        cursor = conn.execute("DELETE FROM quizzes WHERE id=?", (quiz_id,))
        if cursor.rowcount == 0:
            raise HTTPException(404, "Quiz not found")
