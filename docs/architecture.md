# StudyShelf architecture and data flow

See the Mermaid architecture diagram in the repository README. The backend owns prompt construction, model invocation, response validation, persistence, search filtering, and API error mapping. The browser never stores model keys because there are no hosted service credentials. SQLite book rows are the source of truth; FTS5 and sqlite-vec hold search indexes kept in sync by `upsert_book` and `delete_book`.

For generation, the selected persisted book is passed as contextual data to a local SmolLM2 ONNX Runtime GenAI CPU INT4 model. Schema-constrained JSON generation reduces syntax errors. JSON Schema checks required fields and primitive constraints. Additional validation verifies the requested count and category, unique choice IDs, and that the correct answer references a listed choice. The application stores only after these checks pass. These checks do not prove factual correctness; user review remains required.
