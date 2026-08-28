import requests
from config import OLLAMA_BASE_URL, EMBED_MODEL


def embed_text(text: str) -> list[float]:
    resp = requests.post(
        f"{OLLAMA_BASE_URL}/api/embeddings",
        json={"model": EMBED_MODEL, "prompt": text},
        timeout=120,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["embedding"]


def embed_batch(texts: list[str]) -> list[list[float]]:
    # Ollama's /api/embeddings endpoint handles one prompt at a time;
    # loop here (fine for assignment-scale corpora).
    return [embed_text(t) for t in texts]
