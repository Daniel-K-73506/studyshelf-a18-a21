from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.getenv("STUDYSHELF_DB", ROOT / "work" / "studyshelf.db"))
CACHE_DIR = Path(os.getenv("STUDYSHELF_CACHE", ROOT / "work" / "models"))
os.environ.setdefault("HF_HOME", str(CACHE_DIR / "hf-home"))
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
EMBEDDING_MODEL = os.getenv("STUDYSHELF_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
EMBEDDING_DIM = 384
LLM_MODEL_PATH = Path(os.getenv("STUDYSHELF_LLM_MODEL", CACHE_DIR / "SmolLM2-360M-Instruct-Q4_K_M.gguf"))
LLM_MODEL_DIR = Path(os.getenv("STUDYSHELF_LLM_MODEL_DIR", CACHE_DIR / "smollm2-ort-int4-cpu"))
BOOKS_FILE = ROOT / "data" / "books.json"
