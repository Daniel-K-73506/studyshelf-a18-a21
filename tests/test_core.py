import json

import pytest

from studyshelf.db import connect, delete_book, init_db, upsert_book
from studyshelf.quiz import QuizValidationError, validate_quiz


def vector(value=0.0):
    return [value] * 384


def book():
    return {"id": 1, "title": "Test Book", "author": "Test Author", "category": "AI",
            "language": "English", "summary": "A sufficiently long summary for database tests."}


def test_database_crud_and_fts_vector_sync(tmp_path):
    path = tmp_path / "app.db"
    init_db(path)
    upsert_book(book(), vector(), "test-model", path)
    with connect(path) as conn:
        assert conn.execute("SELECT count(*) FROM books").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM books_fts WHERE books_fts MATCH 'Test'").fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM book_vectors").fetchone()[0] == 1
    updated = {**book(), "title": "Updated Test Book"}
    upsert_book(updated, vector(0.1), "test-model", path)
    with connect(path) as conn:
        assert conn.execute("SELECT title FROM books WHERE id=1").fetchone()[0] == "Updated Test Book"
    assert delete_book(1, path)
    assert not delete_book(1, path)
    with connect(path) as conn:
        assert conn.execute("SELECT count(*) FROM books").fetchone()[0] == 0
        assert conn.execute("SELECT count(*) FROM book_vectors").fetchone()[0] == 0


def quiz_payload():
    return {"title": "AI quiz", "category": "AI", "questions": [{
        "prompt": "Which statement is supported by the source?", "choices": [
            {"id": "A", "text": "Supported choice"}, {"id": "B", "text": "Other choice"}, {"id": "C", "text": "Third choice"}],
        "correctChoiceId": "A", "explanation": "The source summary supports this answer."}]}


def test_quiz_contract_accepts_valid_payload():
    assert validate_quiz(quiz_payload(), 1, "AI")["category"] == "AI"


@pytest.mark.parametrize("mutate", [
    lambda p: p["questions"][0].update(correctChoiceId="Z"),
    lambda p: p["questions"][0]["choices"].append({"id": "A", "text": "Duplicate ID"}),
    lambda p: p.update(unexpected="field"),
])
def test_quiz_contract_rejects_bad_payload(mutate):
    payload = quiz_payload(); mutate(payload)
    with pytest.raises(QuizValidationError):
        validate_quiz(payload, 1, "AI")


def test_quiz_contract_rejects_count_and_category_mismatch():
    with pytest.raises(QuizValidationError):
        validate_quiz(quiz_payload(), 2, "AI")
    with pytest.raises(QuizValidationError):
        validate_quiz(quiz_payload(), 1, "SQL")
