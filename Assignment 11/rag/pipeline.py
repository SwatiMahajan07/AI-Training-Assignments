import os

import db
from ingest.pdf_loader import load_pdf
from ingest.confluence_loader import load_confluence_export
from ingest.csv_loader import load_csv
from ingest.chunker import chunk_text
from rag.embeddings import embed_text, embed_batch
from rag.vectorstore import search
from rag.llm import chat
from config import HISTORY_TURNS

SYSTEM_PROMPT = (
    "You are a helpful assistant that answers questions using ONLY the provided "
    "context, which was retrieved from the user's uploaded PDFs, Confluence pages, "
    "and CSV data. \n"
    "- If the answer is not contained in the context, say you don't have that "
    "information in the uploaded documents — do not make things up.\n"
    "- When you use a fact from the context, mention which source it came from "
    "(filename / page / row) briefly.\n"
    "- Use the conversation history to resolve follow-up questions and pronouns "
    "(e.g. 'what about the second one?')."
)


def detect_source_type(filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".pdf":
        return "pdf"
    if ext in (".html", ".htm", ".zip"):
        return "confluence"
    if ext == ".csv":
        return "csv"
    raise ValueError(f"Unsupported file type: {ext}")


def ingest_file(filepath: str, filename: str) -> dict:
    source_type = detect_source_type(filename)

    if source_type == "pdf":
        raw_units = load_pdf(filepath)
    elif source_type == "confluence":
        raw_units = load_confluence_export(filepath)
    elif source_type == "csv":
        raw_units = load_csv(filepath)
    else:
        raise ValueError(f"Unhandled source type: {source_type}")

    # build (text, metadata) chunk list
    all_chunks = []
    for unit in raw_units:
        if source_type == "csv":
            # CSV rows are already row-sized; don't re-chunk them further
            pieces = [unit["text"]]
        else:
            pieces = chunk_text(unit["text"])
        for piece in pieces:
            all_chunks.append({"content": piece, "metadata": unit["metadata"]})

    if not all_chunks:
        raise ValueError("No extractable text found in this file.")

    embeddings = embed_batch([c["content"] for c in all_chunks])
    for c, emb in zip(all_chunks, embeddings):
        c["embedding"] = emb

    doc_id = db.add_document(filename, source_type)
    db.add_chunks(doc_id, all_chunks)

    return {
        "document_id": doc_id,
        "filename": filename,
        "source_type": source_type,
        "chunks_ingested": len(all_chunks),
    }


def _format_context(results: list[dict]) -> str:
    blocks = []
    for r in results:
        meta = r["metadata"]
        if r["source_type"] == "pdf":
            loc = f"page {meta.get('page')}"
        elif r["source_type"] == "confluence":
            loc = meta.get("page_title", r["filename"])
        elif r["source_type"] == "csv":
            loc = f"rows {meta.get('row_start')}-{meta.get('row_end')}"
        else:
            loc = ""
        blocks.append(f"[Source: {r['filename']} | {loc}]\n{r['content']}")
    return "\n\n---\n\n".join(blocks)


def answer_question(conversation_id: int, user_message: str) -> dict:
    # 1. retrieve
    query_emb = embed_text(user_message)
    results = search(query_emb)
    context = _format_context(results) if results else "No relevant documents found."

    # 2. build message list: system + history + new context-augmented question
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    history = db.get_recent_turns(conversation_id, HISTORY_TURNS)
    for turn in history:
        messages.append({"role": turn["role"], "content": turn["content"]})

    user_turn = (
        f"Context from uploaded documents:\n{context}\n\n"
        f"Question: {user_message}"
    )
    messages.append({"role": "user", "content": user_turn})

    # 3. generate
    answer = chat(messages)

    # 4. persist turn (store the plain user_message, not the context-stuffed version,
    #    so history stays clean on repeated turns)
    sources = [
        {"filename": r["filename"], "source_type": r["source_type"], "metadata": r["metadata"], "score": round(r["score"], 3)}
        for r in results
    ]
    db.add_message(conversation_id, "user", user_message)
    db.add_message(conversation_id, "assistant", answer, sources=sources)

    return {"answer": answer, "sources": sources}
