from __future__ import annotations

import csv
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from studyshelf.db import connect, init_db, upsert_book
from studyshelf.embeddings import book_text, encode_many
from studyshelf.search import search_books
from studyshelf.settings import BOOKS_FILE, EMBEDDING_MODEL

QUERIES = json.loads((ROOT / "evaluation" / "queries.json").read_text(encoding="utf-8"))


def build_corpus():
    init_db()
    books = json.loads(BOOKS_FILE.read_text(encoding="utf-8"))
    vectors = encode_many(book_text(book) for book in books)
    for book, vector in zip(books, vectors, strict=True):
        upsert_book(book, vector, EMBEDDING_MODEL)
    return books


def main():
    books = build_corpus()
    with connect() as conn:
        ids = {row[0] for row in conn.execute("SELECT id FROM books")}
    if len(books) != 16 or ids != set(range(1, 17)):
        raise SystemExit("Evaluation requires the same seeded 16-book catalogue (IDs 1–16).")

    records = []
    for item in QUERIES:
        for mode in ("keyword", "semantic"):
            # One untimed warm-up, followed by five measured runs for stable local timing.
            search_books(item["query"], mode=mode, limit=5)
            timings, result_ids = [], []
            for _ in range(5):
                started = time.perf_counter()
                results = search_books(item["query"], mode=mode, limit=5)
                timings.append((time.perf_counter() - started) * 1000)
                result_ids = [record["id"] for record in results]
            relevant = set(item["relevant_ids"])
            hits = len(relevant.intersection(result_ids))
            records.append({
                "query_id": item["id"], "query": item["query"], "mode": mode,
                "relevant_ids": sorted(relevant), "result_ids": result_ids,
                "precision_at_5": hits / 5,
                "recall_at_5": hits / len(relevant),
                "latency_ms_median": round(statistics.median(timings), 3),
                "latency_ms_p95": round(sorted(timings)[min(len(timings)-1, int(.95 * len(timings)))], 3),
                "runs": len(timings), "corpus_size": len(books),
            })

    summary = {}
    for mode in ("keyword", "semantic"):
        subset = [row for row in records if row["mode"] == mode]
        summary[mode] = {
            "queries": len(subset),
            "mean_precision_at_5": round(statistics.mean(row["precision_at_5"] for row in subset), 4),
            "mean_recall_at_5": round(statistics.mean(row["recall_at_5"] for row in subset), 4),
            "median_query_latency_ms": round(statistics.median(row["latency_ms_median"] for row in subset), 3),
            "mean_query_latency_ms": round(statistics.mean(row["latency_ms_median"] for row in subset), 3),
        }
    output = {"corpus_size": len(books), "queries": len(QUERIES), "runs_per_query_mode": 5,
              "metric_note": "P@5=hits/5; Recall@5=hits/judged relevant IDs. Human relevance labels are in queries.json.",
              "summary": summary, "results": records}
    out = ROOT / "evaluation" / "results.json"
    out.write_text(json.dumps(output, indent=2), encoding="utf-8")
    with (ROOT / "evaluation" / "results.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=records[0].keys())
        writer.writeheader(); writer.writerows(records)
    print(json.dumps({"summary": summary, "output": str(out)}, indent=2))


if __name__ == "__main__":
    main()
