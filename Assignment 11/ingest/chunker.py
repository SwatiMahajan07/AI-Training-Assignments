from config import CHUNK_SIZE, CHUNK_OVERLAP


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Simple character-based sliding-window chunker with overlap.
    Splits on paragraph/sentence boundaries where possible to avoid mid-word cuts.
    """
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]

    chunks = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + chunk_size, n)
        # try to break on a paragraph or sentence boundary near the end
        if end < n:
            window = text[start:end]
            for boundary in ["\n\n", ". ", "\n"]:
                idx = window.rfind(boundary)
                if idx > chunk_size * 0.5:  # only accept if it's not too early
                    end = start + idx + len(boundary)
                    break
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= n:
            break
        start = max(end - overlap, start + 1)
    return chunks
