-- StudyShelf practical SQL examples (SQLite 3 with FTS5 and sqlite-vec)

-- 1) Metadata filtering with deterministic ordering.
SELECT id, title, author, category, language
FROM books
WHERE category = 'Security' AND language = 'English'
ORDER BY title;

-- 2) Join each saved quiz to its source book and number of questions.
SELECT q.id, q.title, q.category, b.title AS source_book,
       COUNT(qq.id) AS question_count, q.status, q.created_at
FROM quizzes AS q
JOIN books AS b ON b.id = q.source_book_id
LEFT JOIN quiz_questions AS qq ON qq.quiz_id = q.id
GROUP BY q.id, q.title, q.category, b.title, q.status, q.created_at
ORDER BY q.created_at DESC;

-- 3) Inspect the relational question/answer representation for one quiz.
SELECT qq.position, qq.prompt, qq.choices_json,
       qq.correct_choice_id, qq.explanation
FROM quiz_questions AS qq
WHERE qq.quiz_id = :quiz_id
ORDER BY qq.position;

-- 4) FTS5 keyword retrieval ranked by BM25 (query text is parameterized).
SELECT b.id, b.title, bm25(books_fts) AS lexical_rank
FROM books_fts JOIN books AS b ON b.id = books_fts.rowid
WHERE books_fts MATCH :fts_query
ORDER BY lexical_rank
LIMIT :top_k;

-- 5) sqlite-vec nearest-neighbor query. Bind a JSON array with 384 values.
SELECT rowid AS book_id, distance
FROM book_vectors
WHERE embedding MATCH :query_vector_json AND k = :candidate_count
ORDER BY distance;

-- 6) Referential integrity check; expected to return no rows.
PRAGMA foreign_key_check;
