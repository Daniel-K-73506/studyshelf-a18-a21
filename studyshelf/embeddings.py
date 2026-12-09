from __future__ import annotations

from functools import lru_cache
from typing import Iterable

from fastembed import TextEmbedding

from .settings import CACHE_DIR, EMBEDDING_MODEL


@lru_cache(maxsize=1)
def _model() -> TextEmbedding:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return TextEmbedding(model_name=EMBEDDING_MODEL, cache_dir=str(CACHE_DIR / "fastembed"))


def encode_many(texts: Iterable[str]) -> list[list[float]]:
    values = list(texts)
    if not values:
        return []
    return [vector.tolist() for vector in _model().embed(values, batch_size=32)]


def book_text(book: dict) -> str:
    return f"Title: {book['title']}. Author: {book['author']}. Category: {book['category']}. Summary: {book['summary']}"


def encode_query(text: str) -> list[float]:
    return encode_many([f"Search request: {text}"])[0]
