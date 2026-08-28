import sqlite3
import json
import time
import numpy as np

from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    source_type TEXT NOT NULL,
    uploaded_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    content TEXT NOT NULL,
    metadata TEXT NOT NULL,
    embedding BLOB NOT NULL,
    FOREIGN KEY(document_id) REFERENCES documents(id)
);

CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    role TEXT NOT NULL,       -- 'user' | 'assistant'
    content TEXT NOT NULL,
    sources TEXT,             -- JSON list, only for assistant messages
    created_at REAL NOT NULL,
    FOREIGN KEY(conversation_id) REFERENCES conversations(id)
);
"""


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


# ---------- documents / chunks ----------

def add_document(filename: str, source_type: str) -> int:
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO documents (filename, source_type, uploaded_at) VALUES (?, ?, ?)",
        (filename, source_type, time.time()),
    )
    conn.commit()
    doc_id = cur.lastrowid
    conn.close()
    return doc_id


def add_chunks(document_id: int, chunks: list[dict]):
    """chunks: list of {content, metadata (dict), embedding (list[float])}"""
    conn = get_conn()
    rows = [
        (
            document_id,
            c["content"],
            json.dumps(c["metadata"]),
            np.array(c["embedding"], dtype=np.float32).tobytes(),
        )
        for c in chunks
    ]
    conn.executemany(
        "INSERT INTO chunks (document_id, content, metadata, embedding) VALUES (?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    conn.close()


def list_documents():
    conn = get_conn()
    rows = conn.execute(
        "SELECT d.id, d.filename, d.source_type, d.uploaded_at, COUNT(c.id) as chunk_count "
        "FROM documents d LEFT JOIN chunks c ON c.document_id = d.id "
        "GROUP BY d.id ORDER BY d.uploaded_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_chunks_with_embeddings():
    conn = get_conn()
    rows = conn.execute(
        "SELECT c.id, c.content, c.metadata, c.embedding, d.filename, d.source_type "
        "FROM chunks c JOIN documents d ON d.id = c.document_id"
    ).fetchall()
    conn.close()
    out = []
    for r in rows:
        out.append({
            "id": r["id"],
            "content": r["content"],
            "metadata": json.loads(r["metadata"]),
            "embedding": np.frombuffer(r["embedding"], dtype=np.float32),
            "filename": r["filename"],
            "source_type": r["source_type"],
        })
    return out


# ---------- conversations / messages ----------

def create_conversation(title: str = None) -> int:
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO conversations (title, created_at) VALUES (?, ?)",
        (title, time.time()),
    )
    conn.commit()
    conv_id = cur.lastrowid
    conn.close()
    return conv_id


def list_conversations():
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, title, created_at FROM conversations ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_message(conversation_id: int, role: str, content: str, sources=None):
    conn = get_conn()
    conn.execute(
        "INSERT INTO messages (conversation_id, role, content, sources, created_at) VALUES (?, ?, ?, ?, ?)",
        (conversation_id, role, content, json.dumps(sources) if sources else None, time.time()),
    )
    conn.commit()
    conn.close()


def get_messages(conversation_id: int):
    conn = get_conn()
    rows = conn.execute(
        "SELECT role, content, sources, created_at FROM messages "
        "WHERE conversation_id = ? ORDER BY created_at ASC",
        (conversation_id,),
    ).fetchall()
    conn.close()
    out = []
    for r in rows:
        out.append({
            "role": r["role"],
            "content": r["content"],
            "sources": json.loads(r["sources"]) if r["sources"] else None,
            "created_at": r["created_at"],
        })
    return out


def get_recent_turns(conversation_id: int, turn_pairs: int):
    """Return up to `turn_pairs` most recent (user, assistant) messages, oldest first."""
    msgs = get_messages(conversation_id)
    return msgs[-(turn_pairs * 2):] if msgs else []
