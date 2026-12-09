# StudyShelf — A18 + A21 team project

**Course:** Team Project – IT  
**Topics:** A18 — Embeddings and Vector Databases; A21 — Structured Output and Prompt Engineering  
**Students:** Daniel Kandemiri (73506, A18) and Akhmatov Otabek (73496, A21)  
**Presentation:** 120 minutes, chronological, 60 minutes per presenter

> Individual submission copy owned by Daniel Kandemiri (73506); assigned topic: A18 — Embeddings and Vector Databases. This complete team project includes both A18 and A21. The presentation and shared recording are linked below.

## Required individual links

| Student submitting this copy | Their complete GitHub repository | Shared recording | Direct editable PowerPoint (`.pptx`) |
|---|---|---|---|
| Daniel Kandemiri (73506) | [studyshelf-a18-a21](https://github.com/Daniel-K-73506/studyshelf-a18-a21) | [Shared YouTube recording](https://youtu.be/gXAHvz-3e0E) | [Open editable PowerPoint (.pptx)](https://vistulaedu-my.sharepoint.com/:p:/g/personal/dkandem1_stu_vistula_edu_pl/IQCQlqgCo_MsQLxM7pupt9ijAdwSS2DG73QdoJ8C3SjL5ok?e=nmUSZd) |

Each student individually submits their own repository URL, the same shared recording URL, and the same `.pptx` URL in Platon. Check lecturer access in a signed-out/private browser before submission. The recording opening, title slide, and each README must show both student IDs.

## Project and contributions

StudyShelf is one runnable application joining the team's topics. Learners find books using keyword or semantic retrieval (A18), then generate, inspect, edit, validate, and save a structured quiz grounded in a selected book (A21). The workload is shared equally: both students contribute to the combined application, research, shared deck, recording, and cross-review. The planned speaking order is Daniel's A18 section first (60 consecutive minutes), followed by Otabek's A21 section (60 consecutive minutes). Daniel leads the A18 retrieval explanation and fixed-query comparison; Otabek leads the A21 structured-output and prompt-engineering explanation. Both collaborate on the integrated app, cross-review materials, and prepare the shared demo. Each presents their topic block for 60 consecutive minutes, in that order.

## Learning objectives

By the end, learners can:

1. Explain token embeddings, vector similarity, candidate ranking, metadata filters, and the difference between lexical and semantic search.
2. Run a fixed-query comparison using human relevance judgments, Precision@5, Recall@5, and measured local latency.
3. Design a prompt and JSON Schema contract, distinguish structural from business-rule validation, and reject unsafe or malformed model output before persistence.
4. Trace a request through a local REST API, SQLite FTS5, sqlite-vec, the embedding model, and the local language model.
5. Reproduce the app, SQL queries, tests, and evaluation from a fresh checkout, then explain limitations and design tradeoffs.

## 120-minute presentation outline

The recorded talk is planned as one chronological two-hour session. Speaker notes must remain aligned to final slides and actual narration. Timing here should be reconciled against the final deck before recording.

| Time | Block | Presenter | Content |
|---|---|---|---|
| 00:00–60:00 | A18 — Embeddings and Vector Databases | Daniel Kandemiri (73506) | Problem and objectives; embedding concepts; similarity and ranking; vector storage and metadata; StudyShelf architecture; data lifecycle and CRUD; SQL/FTS5/vector retrieval; API and UI walkthrough; fixed-query evaluation; measured tradeoffs and limitations |
| 60:00–120:00 | A21 — Structured Output and Prompt Engineering | Akhmatov Otabek (73496) | Prompt design; output contracts and JSON Schema; prompt/data trust boundaries; local quiz generation; backend validation; persistence and editing flow; API walkthrough; valid and invalid cases; tests, SQL relations, errors, design tradeoffs, extension, summary |

**Required materials:** editable PowerPoint with notes on narrated slides, shared video, runnable code, API examples, SQL examples, test evidence, evaluation outputs, real application screenshots, and accessible student-specific repository copies. Any additional slides are marked appendix and are not included in the 120-minute spoken track.

## Application architecture

```mermaid
flowchart LR
  UI[Browser UI] --> API[FastAPI REST API]
  API --> DB[(SQLite: books, quizzes, questions)]
  API --> FTS[SQLite FTS5 keyword index]
  API --> VEC[sqlite-vec 384D vectors]
  EMB[FastEmbed: all-MiniLM-L6-v2] --> VEC
  EMB --> DB
  API -->|selected book + prompt| LLM[Local SmolLM2 ONNX Runtime GenAI CPU INT4]
  LLM -->|constrained JSON| VALID[JSON Schema + business validation]
  VALID -->|valid draft only| DB
  VALID -->|invalid output| ERR[Error returned; no save]
```

On an empty database, the API reads the 16 fictional records from `data/books.json`, calculates one 384-dimensional embedding per book and writes the book, FTS row, and vector row. Book create/update refresh all three records; delete removes them and cascades quiz relations. Semantic search embeds the query and asks sqlite-vec for nearest vectors; keyword search uses safely quoted FTS terms; hybrid search combines ranks with reciprocal rank fusion. Category and language filters are applied to results. Quiz generation sends the selected source summary as untrusted data to a local instruction model with a grammar derived from the JSON Schema; application validation also checks requested count, category, unique choice IDs, and answer membership. Only validated quizzes are persisted. Generated question factual quality still needs human review.

## Contents and materials

| Required material | Path |
|---|---|
| Application source | `studyshelf/` |
| Fictional, fixed book corpus | `data/books.json` |
| Fixed queries and relevance judgments | `evaluation/queries.json` |
| Measured evaluation results (created by running the script) | `evaluation/results.json`, `evaluation/results.csv` |
| Database schema and examples | `sql/examples.sql` |
| Automated tests | `tests/` |
| Setup/model download helper | `scripts/download_models.py` |
| Architecture | This README and `docs/architecture.md` |
| Screenshot index | `docs/screenshots/README.md` |
| Catalogue/search controls | [`01-homepage.png`](docs/screenshots/01-homepage.png) |
| Keyword results | [`02-keyword-search.png`](docs/screenshots/02-keyword-search.png) |
| Semantic results | [`03-semantic-search.png`](docs/screenshots/03-semantic-search.png) |
| Generated quiz quality-review example | [`04-generated-quiz-review.png`](docs/screenshots/04-generated-quiz-review.png) |
| Invalid JSON error; not saved | [`05-invalid-json-error.png`](docs/screenshots/05-invalid-json-error.png) |
| Working application screenshots | Actual local-app captures in `docs/screenshots/`; see the screenshot index there. |
| Editable presentation and notes | `presentation/StudyShelf-A18-A21.pptx` (21 slides; notes on all slides, including evidence appendix slides 19–21) and `presentation/speaker-script.md` |
| Shared editable PowerPoint (`.pptx`) | [Open in SharePoint](https://vistulaedu-my.sharepoint.com/:p:/g/personal/dkandem1_stu_vistula_edu_pl/IQCQlqgCo_MsQLxM7pupt9ijAdwSS2DG73QdoJ8C3SjL5ok?e=nmUSZd) |
| Shared video recording | [Watch on YouTube](https://youtu.be/gXAHvz-3e0E) |

## Prerequisites and setup

- Python 3.12 (tested); Windows 11 environment for the captured verification.
- No paid account or external inference API is required. Internet access is needed once to install packages and download the open models; after caching, runtime model inference is local.
- SQLite FTS5, bundled with Python; `sqlite-vec` extension package.
- Embeddings: FastEmbed `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions).
- Quiz generation: ONNX Runtime GenAI `0.20.0`; CPU-quantized SmolLM2-360M-Instruct model (~250 MB) from the linked model repository.

### Windows PowerShell clean-checkout commands

```powershell
git clone <this-student-repository-url> studyshelf
cd studyshelf
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
New-Item -ItemType Directory -Force .\work\pip-temp | Out-Null
$env:TEMP = "$PWD\work\pip-temp"
$env:TMP = $env:TEMP
python -m pip install -e ".[dev]"
python scripts\download_models.py
python -m pytest
python evaluation\run.py
python scripts\smoke_test.py
python -m uvicorn studyshelf.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. Initial startup embeds 16 books if the local database does not exist. Cached model/data paths are under ignored `work/`. To reset the demo database, stop the server and delete `work/studyshelf.db`; startup seeds it again. The embedding model downloads automatically on the first encoding call. The LLM model is separately downloaded with the documented script. Do not add model weights, database files, secrets, or real personal data to Git.

### Standalone search command

From the repository root, search the seeded local catalogue directly:

```powershell
# Direct file launch
python .\studyshelf\search.py "combine tables for business data" --mode keyword --top-k 5

# Equivalent package launch
python -m studyshelf.search "combine tables for business data" --mode semantic --top-k 5
```

Supported modes are `keyword`, `semantic`, and `hybrid`; optional filters are `--category` and `--language`. The first run initializes the local database and embeds the 16-book catalogue if it is empty, so it may download the embedding model. This CLI prints JSON results. To use the browser interface, run the Uvicorn command above and open `http://127.0.0.1:8000`.

### Environment configuration

Optional variables are documented in `.env.example` (the current app reads process environment directly): `STUDYSHELF_DB` changes the SQLite database path, `STUDYSHELF_CACHE` changes local model cache, `STUDYSHELF_EMBEDDING_MODEL` selects the embedding model, and `STUDYSHELF_LLM_MODEL_DIR` changes the ONNX model directory. Defaults are local paths under `work/`. No tokens are needed or expected.

## API examples

Base URL: `http://127.0.0.1:8000`

```powershell
# List books
Invoke-RestMethod http://127.0.0.1:8000/api/books

# Keyword and semantic search use the same seeded corpus
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/search `
  -ContentType 'application/json' -Body '{"query":"how can I combine related tables","mode":"keyword","top_k":5}'
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/search `
  -ContentType 'application/json' -Body '{"query":"how can I combine related tables","mode":"semantic","top_k":5}'

# Filter the semantic results
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/search `
  -ContentType 'application/json' -Body '{"query":"protect personal information","mode":"hybrid","category":"Security","top_k":5}'

# Create a quiz for book 4, with three questions in AI category
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/books/4/quizzes `
  -ContentType 'application/json' -Body '{"count":3,"category":"AI"}'
```

Other routes: `GET /api/health`, `GET /api/books[?category=&language=]`, `GET /api/books/{id}`, `POST /api/books`, `PUT /api/books/{id}`, `DELETE /api/books/{id}`, `GET /api/quizzes`, `GET /api/quizzes/{id}`, `PUT /api/quizzes/{id}`, and `DELETE /api/quizzes/{id}`. Open `/docs` for the live OpenAPI interface. A missing local quiz model returns HTTP 503; an invalid generated draft returns HTTP 502 and is not saved; invalid edited content returns HTTP 422.

## SQL examples

See `sql/examples.sql`. The schema uses relational metadata and quiz tables alongside the FTS/vector virtual tables. Examples include category/language filtering, quiz-to-source joins, question counts, and integrity-oriented queries. sqlite-vec supports vector distance SQL; SQLite FTS5 supports full text ranking. The Python application maintains FTS and vector rows in the same logical write path as book CRUD.

## Fixed search comparison and test evidence

`evaluation/queries.json` defines eight fixed queries and explicit human relevance-ID judgments over the same 16 fictional books. `python evaluation\run.py` measures both keyword and semantic modes using those same items. It warms each mode, then runs each query/mode five times; it reports per-query result IDs, Precision@5, Recall@5, median/p95 observed query latency and aggregate averages/median in JSON and CSV. Precision@5 is relevant retrieved IDs divided by 5; Recall@5 is relevant retrieved IDs divided by the query's judged relevant IDs. The human labels are a small subjective benchmark, not an external ground-truth dataset. Timings depend on hardware/cache and are not comparable as a universal performance claim.

**Measured clean-checkout run (8 Dec 2026, Windows, Python 3.12):** both methods used the same 16 books and 8 relevance-judged queries; one warm-up and five timed calls per query/mode. Keyword search mean P@5 **0.275**, mean Recall@5 **0.9375**, median query latency **2.346 ms** (mean of query medians **2.628 ms**). Semantic search mean P@5 **0.300**, mean Recall@5 **1.0000**, median query latency **15.149 ms** (mean of query medians **15.464 ms**). Query latency includes semantic query embedding and database retrieval but excludes model loading; keyword figures include FTS retrieval. Full per-query IDs, latency samples and aggregate JSON/CSV are in `evaluation/results.json` and `evaluation/results.csv`. These are one local run on a small, fictional corpus with subjective relevance labels; they do not prove semantic search is generally more relevant or a faster approach. The test evidence is in `docs/test-evidence.md`. Clean source-checkout pytest passed (6 tests); evaluation completed using the cached environment/models. The real API smoke flow printed PASS but ended with Windows native status `0xC0000409`; see the test evidence for this limitation.

## Errors, tradeoffs, and limitations

- Keyword search is transparent and inexpensive but exact vocabulary can miss paraphrases. Semantic search handles related phrasing but may rank topical false positives and incurs embedding work. Hybrid RRF combines ranks without pretending that lexical scores and vector distances share units.
- This demo uses SQLite FTS5 plus sqlite-vec to keep the project local and reproducible; it is not PostgreSQL/pgvector and does not model production-scale concurrent indexing. Search retrieves the vector candidate list before metadata filtering, so selective filters can return fewer than `top_k` items.
- The small local generator may produce weak or unsupported content. JSON grammar constrains syntax; JSON Schema and business checks constrain structure and relations, not factual correctness. A human must review generated quiz questions before teaching use.
- Summaries are passed as untrusted data and are explicitly excluded from the instruction hierarchy. This is a demonstration safeguard, not a complete prompt-injection defense.
- If model download is unavailable, A18 search can run after installing packages and downloading the embedding model; local A21 generation requires the ONNX weights. No API credentials are used.

## References

- [Sentence Transformers — semantic search](https://sbert.net/examples/sentence_transformer/applications/semantic-search/README.html) — embedding retrieval concepts.
- [FastEmbed supported models](https://qdrant.github.io/fastembed/examples/Supported_Models/) — model identity and output dimensions.
- [sqlite-vec documentation](https://github.com/asg017/sqlite-vec) — local vector extension/API.
- [SQLite FTS5 documentation](https://www.sqlite.org/fts5.html) — lexical indexing and ranking.
- [Stanford Introduction to Information Retrieval](https://nlp.stanford.edu/IR-book/pdf/irbookonlinereading.pdf) — retrieval foundations and evaluation.
- [Reciprocal Rank Fusion paper](https://doi.org/10.1145/1571941.1572114) — hybrid ranking.
- [JSON Schema getting started](https://json-schema.org/learn/getting-started-step-by-step) — structured output contract.
- [SmolLM2-360M-Instruct ONNX Runtime GenAI CPU model](https://huggingface.co/gianlucamazza/SmolLM2-360M-Instruct-ort-genai-int4-cpu) — converted int4 CPU model; model-card license/attribution applies.
- [ONNX Runtime GenAI](https://github.com/microsoft/onnxruntime-genai) — local inference and constrained decoding runtime.
- [OWASP prompt injection prevention cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html) — threat model and mitigations.
- [FastAPI](https://fastapi.tiangolo.com/), [Pydantic](https://docs.pydantic.dev/), [pytest](https://docs.pytest.org/) — API, input models, and tests.

