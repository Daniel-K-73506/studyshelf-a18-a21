# Verification evidence

## Automated unit and database checks

Command: `python -m pytest`

Observed result in the current development checkout: `6 passed`.

The six passing tests cover SQLite book upsert/delete, FTS5/vector index synchronization, valid quiz schema acceptance, duplicate and invalid answer rejection, unexpected-field rejection, and requested count/category mismatch rejection.

## End-to-end local API smoke run

Command: `python scripts/smoke_test.py`

Observed flow:

1. API lifespan initialized the local DB and seeded all 16 fictional books.
2. `GET /`, `GET /static/app.js`, and `GET /api/health` returned successfully.
3. Keyword and semantic `POST /api/search` both returned five records for the same query.
4. A request for an invalid quiz count returned HTTP 422.
5. Local ONNX Runtime GenAI produced one AI quiz question from book 4; JSON Schema and business validation accepted the draft; the API returned HTTP 201 and `GET /api/quizzes/{id}` read it back.
6. An invalid edit returned HTTP 422 and the previously persisted quiz title remained unchanged.

The returned question has unique choice IDs and a listed correct answer. The small model repeated a distractor idea in the generated content, which is why the UI describes this as an editable draft and calls for human quality review. The API smoke output concluded with `"result": "PASS"`; however, the Windows process ended with native status `0xC0000409` after emitting the payload. See the process exit caveat below.

## Search comparison

See `evaluation/results.json` for actual observed IDs and query-level measurements. The experiment does not benchmark approximate vector indexes: `sqlite-vec` performed exact top-k on the 16-record corpus. The comparison is keyword FTS5 versus semantic embedding search only.


## Process exit caveat (observed 8 Dec 2026)

The asynchronous HTTP smoke test printed its JSON result with `"result": "PASS"`, including HTTP 201 generation, HTTP 422 invalid count/edit, and persisted quiz readback. The command nevertheless ended with Windows native status `0xC0000409` after printing the payload, with no Python traceback in captured output. Treat the exercised HTTP flow as observed, but the interpreter teardown/process exit as unresolved; do not describe the full smoke command as a clean exit until this is diagnosed. The generated question also repeated a distractor idea, confirming the need for human review.


## Clean-checkout verification

Code checkout: detached worktree at commit `c224c35e3f5ef9d57731a1f2f88a44325cf91fb1`. `python -m pytest` from this checkout: **6 passed in 0.74s**. `python evaluation/run.py` from this checkout completed on the fixed 16-book/8-query set; actual summary: keyword mean P@5 0.275, mean Recall@5 0.9375, median of query medians 2.346 ms, mean of query medians 2.628 ms; semantic mean P@5 0.300, mean Recall@5 1.0, median 15.149 ms, mean 15.464 ms. The run used the already-installed project virtual environment and cached model weights from the development workspace because a fresh package installation hit Windows path-length and slow package-download constraints. The application source and evaluation ran from the detached clean checkout; this verifies a clean source tree, but not a fully fresh environment/model download.

The same clean checkout smoke flow initialized 16 books, returned five results for both search modes, generated and persisted a quiz through the local ONNX model, rejected invalid count/edit with HTTP 422, and confirmed the stored quiz remained unchanged. It printed `"result": "PASS"` and then the process ended with native status `0xC0000409`. The generated response contained duplicate distractor wording. Both the shutdown issue and generated-content quality require human awareness.


## Standalone search launch regression

From the repository root, both supported entry points were run with the fixed local database and query `combine tables for business data`:

- `python studyshelf/search.py "combine tables for business data" --mode keyword --top-k 5` returned five JSON results (first result ID 2) and exited successfully.
- `python -m studyshelf.search "combine tables for business data" --mode keyword --top-k 3` returned three JSON results (IDs 2, 1, 12) and exited successfully.

This verifies the direct-file launch no longer raises `ImportError: attempted relative import with no known parent package`.
