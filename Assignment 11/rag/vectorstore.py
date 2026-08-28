import numpy as np
from db import get_all_chunks_with_embeddings
from config import TOP_K


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def search(query_embedding: list[float], top_k: int = TOP_K) -> list[dict]:
    """Loads all stored chunk embeddings and ranks by cosine similarity.
    Fine for demo/assignment-scale corpora (thousands of chunks); for larger
    corpora swap this for a proper ANN index (e.g. FAISS)."""
    chunks = get_all_chunks_with_embeddings()
    if not chunks:
        return []

    q = np.array(query_embedding, dtype=np.float32)
    scored = []
    for c in chunks:
        sim = cosine_similarity(q, c["embedding"])
        scored.append((sim, c))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = scored[:top_k]

    results = []
    for sim, c in top:
        results.append({
            "score": sim,
            "content": c["content"],
            "metadata": c["metadata"],
            "filename": c["filename"],
            "source_type": c["source_type"],
        })
    return results
