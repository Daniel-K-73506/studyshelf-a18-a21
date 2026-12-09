"""Exercise the local HTTP API, embedding search, quiz model, validation, and UI."""
from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
WORK.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT))
os.environ.setdefault("STUDYSHELF_DB", str(WORK / "smoke.db"))
os.environ.setdefault("STUDYSHELF_CACHE", str(WORK / "models"))
os.environ.setdefault("STUDYSHELF_LLM_MODEL_DIR", str(WORK / "models" / "smollm2-ort-int4-cpu"))

from studyshelf.main import app


async def run_smoke() -> None:
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://studyshelf.test") as client:
            health = await client.get("/api/health")
            assert health.status_code == 200 and health.json()["books"] == 16, health.text
            assert (await client.get("/")).status_code == 200
            assert (await client.get("/static/app.js")).status_code == 200
            keyword = await client.post("/api/search", json={"query": "combine tables for business data", "mode": "keyword", "top_k": 5})
            semantic = await client.post("/api/search", json={"query": "combine tables for business data", "mode": "semantic", "top_k": 5})
            assert keyword.status_code == semantic.status_code == 200, (keyword.text, semantic.text)
            assert len(keyword.json()["items"]) == len(semantic.json()["items"]) == 5
            invalid = await client.post("/api/books/4/quizzes", json={"count": 0, "category": "AI"})
            assert invalid.status_code == 422, invalid.text
            generated = await client.post("/api/books/4/quizzes", json={"count": 1, "category": "AI"})
            assert generated.status_code == 201, generated.text
            quiz = generated.json()
            assert len(quiz["questions"]) == 1 and quiz["status"] == "validated_draft"
            persisted = await client.get(f"/api/quizzes/{quiz['id']}")
            assert persisted.status_code == 200
            bad_edit = await client.put(f"/api/quizzes/{quiz['id']}", json={"title": "Bad", "category": "AI", "questions": [{"prompt": "invalid"}]})
            assert bad_edit.status_code == 422, bad_edit.text
            saved = (await client.get(f"/api/quizzes/{quiz['id']}" )).json()
            assert saved["title"] == quiz["title"], "Rejected edit must not change the stored quiz"
            print(json.dumps({"health": health.json(), "keyword_ids": [x["id"] for x in keyword.json()["items"]],
                              "semantic_ids": [x["id"] for x in semantic.json()["items"]],
                              "quiz_id": quiz["id"], "quiz_title": quiz["title"],
                              "questions": quiz["questions"], "invalid_input_status": invalid.status_code,
                              "invalid_edit_status": bad_edit.status_code, "result": "PASS"}, indent=2))


if __name__ == "__main__":
    asyncio.run(run_smoke())
