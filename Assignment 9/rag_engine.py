"""
rag_engine.py
--------------
A minimal, dependency-light RAG (Retrieval-Augmented Generation) engine
built from scratch on top of Ollama, with no LangChain/LlamaIndex.

Pipeline:
    1. DocumentLoader  - extract raw text from PDF / DOCX / TXT / MD files
    2. TextChunker     - split text into overlapping chunks
    3. OllamaEmbedder  - turn each chunk (and each query) into a vector
    4. VectorStore     - store chunk vectors, retrieve by cosine similarity
    5. RAGPipeline      - glue it together: index() and ask()

Every class below is intentionally small and readable so you can explain
each step in an assignment write-up.
"""

from __future__ import annotations

import json
import os
import pickle
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Tuple

import numpy as np
import ollama


# --------------------------------------------------------------------------
# 1. Document loading
# --------------------------------------------------------------------------

class DocumentLoader:
    """Extracts plain text from a handful of common file types."""

    SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}

    @staticmethod
    def load(file_path: str) -> str:
        ext = Path(file_path).suffix.lower()
        if ext == ".pdf":
            return DocumentLoader._load_pdf(file_path)
        elif ext == ".docx":
            return DocumentLoader._load_docx(file_path)
        elif ext in (".txt", ".md"):
            return DocumentLoader._load_text(file_path)
        else:
            raise ValueError(
                f"Unsupported file type '{ext}'. "
                f"Supported: {DocumentLoader.SUPPORTED_EXTENSIONS}"
            )

    @staticmethod
    def _load_pdf(file_path: str) -> str:
        from pypdf import PdfReader

        reader = PdfReader(file_path)
        pages = []
        for page in reader.pages:
            text = page.extract_text() or ""
            pages.append(text)
        return "\n\n".join(pages)

    @staticmethod
    def _load_docx(file_path: str) -> str:
        import docx  # python-docx

        doc = docx.Document(file_path)
        return "\n".join(p.text for p in doc.paragraphs)

    @staticmethod
    def _load_text(file_path: str) -> str:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()


# --------------------------------------------------------------------------
# 2. Chunking
# --------------------------------------------------------------------------

class TextChunker:
    """
    Splits long text into overlapping chunks.

    Overlap matters: without it, a sentence that spans a chunk boundary
    loses context on one side. We chunk by words (not raw characters) so
    we don't cut a word in half.
    """

    def __init__(self, chunk_size: int = 500, overlap: int = 80):
        if overlap >= chunk_size:
            raise ValueError("overlap must be smaller than chunk_size")
        self.chunk_size = chunk_size
        self.overlap = overlap

    def split(self, text: str) -> List[str]:
        # Normalize whitespace so chunk boundaries are predictable.
        text = re.sub(r"\s+", " ", text).strip()
        words = text.split(" ")
        if not words:
            return []

        chunks = []
        step = self.chunk_size - self.overlap
        for start in range(0, len(words), step):
            chunk_words = words[start : start + self.chunk_size]
            chunk = " ".join(chunk_words).strip()
            if chunk:
                chunks.append(chunk)
            if start + self.chunk_size >= len(words):
                break
        return chunks


# --------------------------------------------------------------------------
# 3. Embeddings via Ollama
# --------------------------------------------------------------------------

class OllamaEmbedder:
    """Wraps Ollama's embedding endpoint."""

    def __init__(self, model: str = "nomic-embed-text", host: str | None = None):
        self.model = model
        self.client = ollama.Client(host=host) if host else ollama.Client()

    def embed(self, text: str) -> np.ndarray:
        response = self.client.embeddings(model=self.model, prompt=text)
        return np.array(response["embedding"], dtype=np.float32)

    def embed_batch(self, texts: List[str]) -> np.ndarray:
        # Ollama's Python client embeds one prompt at a time; we loop here.
        # (Fine for local use / assignment scale; batch APIs exist for scale.)
        vectors = [self.embed(t) for t in texts]
        return np.vstack(vectors)


# --------------------------------------------------------------------------
# 4. Vector store (in-memory, cosine similarity)
# --------------------------------------------------------------------------

@dataclass
class Chunk:
    text: str
    source: str
    chunk_index: int


class VectorStore:
    """
    A minimal in-memory vector store. No FAISS/Chroma — just a numpy
    matrix of embeddings and a cosine-similarity search over it. This is
    plenty fast for a personal document collection (thousands of chunks).
    """

    def __init__(self):
        self.chunks: List[Chunk] = []
        self.vectors: np.ndarray | None = None  # shape (n_chunks, dim)

    def add(self, chunks: List[Chunk], vectors: np.ndarray) -> None:
        if self.vectors is None:
            self.vectors = vectors
        else:
            self.vectors = np.vstack([self.vectors, vectors])
        self.chunks.extend(chunks)

    def is_empty(self) -> bool:
        return self.vectors is None or len(self.chunks) == 0

    def search(self, query_vector: np.ndarray, top_k: int = 4) -> List[Tuple[Chunk, float]]:
        if self.is_empty():
            return []

        # Cosine similarity = dot product of L2-normalized vectors.
        matrix_norm = self.vectors / (
            np.linalg.norm(self.vectors, axis=1, keepdims=True) + 1e-10
        )
        query_norm = query_vector / (np.linalg.norm(query_vector) + 1e-10)
        similarities = matrix_norm @ query_norm  # shape (n_chunks,)

        top_k = min(top_k, len(self.chunks))
        top_indices = np.argsort(-similarities)[:top_k]
        return [(self.chunks[i], float(similarities[i])) for i in top_indices]

    # --- persistence, so you don't have to re-embed every run ---

    def save(self, path: str) -> None:
        with open(path, "wb") as f:
            pickle.dump({"chunks": self.chunks, "vectors": self.vectors}, f)

    @classmethod
    def load(cls, path: str) -> "VectorStore":
        store = cls()
        if os.path.exists(path):
            with open(path, "rb") as f:
                data = pickle.load(f)
            store.chunks = data["chunks"]
            store.vectors = data["vectors"]
        return store


# --------------------------------------------------------------------------
# 5. The RAG pipeline itself
# --------------------------------------------------------------------------

SYSTEM_PROMPT = """You are a helpful assistant answering questions using ONLY the \
provided context from the user's own documents. \
If the answer isn't in the context, say you don't know — do not make things up. \
Always be concise. When useful, mention which source the info came from."""


@dataclass
class RAGPipeline:
    chat_model: str = "llama3.2"
    embed_model: str = "nomic-embed-text"
    chunk_size: int = 500
    chunk_overlap: int = 80
    top_k: int = 4
    ollama_host: str | None = None

    def __post_init__(self):
        self.loader = DocumentLoader()
        self.chunker = TextChunker(self.chunk_size, self.chunk_overlap)
        self.embedder = OllamaEmbedder(self.embed_model, self.ollama_host)
        self.store = VectorStore()
        self.client = ollama.Client(host=self.ollama_host) if self.ollama_host else ollama.Client()

    # ---- Indexing ----

    def index_file(self, file_path: str) -> int:
        """Load, chunk, embed, and store one file. Returns #chunks added."""
        raw_text = self.loader.load(file_path)
        raw_chunks = self.chunker.split(raw_text)
        if not raw_chunks:
            return 0

        vectors = self.embedder.embed_batch(raw_chunks)
        chunk_objs = [
            Chunk(text=c, source=Path(file_path).name, chunk_index=i)
            for i, c in enumerate(raw_chunks)
        ]
        self.store.add(chunk_objs, vectors)
        return len(chunk_objs)

    # ---- Querying ----

    def ask(self, question: str) -> dict:
        """
        Retrieve relevant chunks for `question`, build a grounded prompt,
        and ask the chat model. Returns the answer plus the sources used.
        """
        if self.store.is_empty():
            return {
                "answer": "No documents have been indexed yet. Upload and process some files first.",
                "sources": [],
            }

        query_vector = self.embedder.embed(question)
        retrieved = self.store.search(query_vector, top_k=self.top_k)

        context_blocks = []
        for chunk, score in retrieved:
            context_blocks.append(
                f"[Source: {chunk.source}, chunk {chunk.chunk_index}]\n{chunk.text}"
            )
        context = "\n\n---\n\n".join(context_blocks)

        user_prompt = (
            f"Context from documents:\n\n{context}\n\n"
            f"Question: {question}\n\n"
            f"Answer using only the context above."
        )

        response = self.client.chat(
            model=self.chat_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )

        answer = response["message"]["content"]
        sources = [
            {"source": c.source, "chunk_index": c.chunk_index, "score": round(s, 3)}
            for c, s in retrieved
        ]
        return {"answer": answer, "sources": sources}
