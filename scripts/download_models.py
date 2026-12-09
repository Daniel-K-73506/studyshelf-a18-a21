from pathlib import Path
import sys
import os

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studyshelf.settings import CACHE_DIR
os.environ.setdefault("HF_HOME", str(CACHE_DIR / "hf-home"))
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
from huggingface_hub import snapshot_download

if __name__ == "__main__":
    target = CACHE_DIR / "smollm2-ort-int4-cpu"
    target.parent.mkdir(parents=True, exist_ok=True)
    snapshot_download(
        repo_id="gianlucamazza/SmolLM2-360M-Instruct-ort-genai-int4-cpu",
        local_dir=target,
        ignore_patterns=["*.md", ".gitattributes"],
    )
    print(f"Local ONNX Runtime quiz model downloaded to {target}")
