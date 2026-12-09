from __future__ import annotations

import re
import sqlite3
import json
import argparse
import sys
from pathlib import Path

# Support both `python -m studyshelf.search ...` and direct execution of this
# file (`python studyshelf/search.py ...`). Direct execution otherwise has no
# package context, so Python cannot resolve the relative imports below.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    __package__ = "studyshelf"

from .db import connect, row_to_book
from .embeddings import encode_query


def _passes(book: dict, category: str | None, language: str | None) -> bool:
    return (not category or book["category"].casefold() == category.casefold()) and (
        not language or book["language"].casefold() == language.casefold()
    )


def _semantic(query: str, candidate_count: int) -> list[dict]:
    vector = encode_query(query)
    with connect() as conn:
        matches = conn.execute(
            """SELECT rowid AS id, distance FROM book_vectors
               WHERE embedding MATCH ? AND k = ? ORDER BY distance""",
            (json.dumps(vector), candidate_count),
        ).fetchall()
        results = []
        for rank, match in enumerate(matches, start=1):
            row = conn.execute("SELECT * FROM books WHERE id=?", (match["id"],)).fetchone()
            if row:
                book = row_to_book(row)
                book.update({"distance": float(match["distance"]), "rank": rank, "mode": "semantic"})
                results.append(book)
        return results


def _keyword(query: str, candidate_count: int) -> list[dict]:
    tokens = re.findall(r"[\w-]+", query, flags=re.UNICODE)
    if not tokens:
        return []
    # Quote terms so user text cannot inject FTS operators; OR keeps natural language broad.
    fts_query = " OR ".join('"' + token.replace('"', '""') + '"' for token in tokens)
    with connect() as conn:
        try:
            rows = conn.execute(
                """SELECT b.*, bm25(books_fts) AS lexical_rank FROM books_fts
                   JOIN books b ON b.id=books_fts.rowid
                   WHERE books_fts MATCH ? ORDER BY lexical_rank LIMIT ?""",
                (fts_query, candidate_count),
            ).fetchall()
        except sqlite3.OperationalError:
            # Safe fallback for an FTS query rejected by a SQLite build.
            like = "%" + "%".join(tokens) + "%"
            rows = conn.execute(
                "SELECT * FROM books WHERE title LIKE ? OR summary LIKE ? OR author LIKE ? LIMIT ?",
                (like, like, like, candidate_count),
            ).fetchall()
        results=[]
        for rank,row in enumerate(rows,start=1):
            book=row_to_book(row)
            book.update({"lexical_rank":float(row["lexical_rank"]) if "lexical_rank" in row.keys() else None,
                         "rank":rank,"mode":"keyword"})
            results.append(book)
        return results


def search_books(query: str, mode: str = "semantic", category: str | None = None,
                 language: str | None = None, limit: int = 5) -> list[dict]:
    candidate_count = 200
    if mode == "keyword":
        ranked = _keyword(query, candidate_count)
    elif mode == "semantic":
        ranked = _semantic(query, candidate_count)
    elif mode == "hybrid":
        lexical = _keyword(query, candidate_count)
        semantic = _semantic(query, candidate_count)
        scores: dict[int, float] = {}
        books: dict[int, dict] = {}
        for results in (lexical, semantic):
            for rank, book in enumerate(results, start=1):
                books[book["id"]] = book
                scores[book["id"]] = scores.get(book["id"], 0.0) + 1.0 / (60 + rank)
        ranked = [dict(books[book_id], rrf_score=score, mode="hybrid")
                  for book_id,score in sorted(scores.items(), key=lambda pair: pair[1], reverse=True)]
    else:
        raise ValueError("mode must be keyword, semantic, or hybrid")
    filtered=[book for book in ranked if _passes(book,category,language)]
    return filtered[:max(1,min(int(limit),20))]


def main() -> None:
    """Search the local StudyShelf database from the command line."""
    parser = argparse.ArgumentParser(description="Search the local StudyShelf book catalogue.")
    parser.add_argument("query", help="Text to search for")
    parser.add_argument("--mode", choices=("keyword", "semantic", "hybrid"), default="semantic")
    parser.add_argument("--category")
    parser.add_argument("--language")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    # Match the app startup behavior so the CLI works on a new local database.
    from .db import connect, init_db, upsert_book
    from .embeddings import book_text, encode_many
    from .settings import BOOKS_FILE, EMBEDDING_MODEL

    init_db()
    with connect() as conn:
        empty = conn.execute("SELECT count(*) FROM books").fetchone()[0] == 0
    if empty:
        books = json.loads(BOOKS_FILE.read_text(encoding="utf-8"))
        vectors = encode_many(book_text(book) for book in books)
        for book, vector in zip(books, vectors, strict=True):
            upsert_book(book, vector, EMBEDDING_MODEL)

    results = search_books(args.query, mode=args.mode, category=args.category,
                           language=args.language, limit=args.top_k)
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
