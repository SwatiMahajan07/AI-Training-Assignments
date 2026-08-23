# RAG Chatbot — LangChain + FAISS/Qdrant + OpenAI/Ollama

A document Q&A chatbot that answers questions over your own PDF/text files using
Retrieval-Augmented Generation (RAG). Built to be **modular**: swap vector store
(FAISS ↔ Qdrant) or LLM/embeddings provider (OpenAI ↔ Ollama) by editing `.env` —
no code changes needed. This is deliberately useful for an assignment that wants
you to demonstrate understanding of *both* options.

## 1. Architecture

```
                 ┌─────────────────┐
  PDFs / .txt →  │  document_loader │  (PyPDFLoader / TextLoader)
                 └────────┬─────────┘
                          │  split into chunks
                          ▼
                 ┌─────────────────┐
                 │  text splitter   │  (RecursiveCharacterTextSplitter)
                 └────────┬─────────┘
                          │  chunks
                          ▼
                 ┌─────────────────┐        embeddings via
                 │   embeddings     │  ───   OpenAI or Ollama
                 └────────┬─────────┘
                          │  vectors
                          ▼
                 ┌─────────────────┐
                 │  vector store    │  FAISS (local file) or Qdrant (local/cloud)
                 └────────┬─────────┘
                          │  retriever (top-k similarity search)
                          ▼
   User query  → ┌─────────────────┐        LLM via
                 │ ConversationalRetrievalChain │ ── OpenAI or Ollama
                 └────────┬─────────┘
                          │
                          ▼
                 Answer + cited source chunks
```

**Pipeline stages:**
1. **Ingestion** (`ingest.py`) — load PDFs/text → split into overlapping chunks →
   embed → persist to FAISS or Qdrant.
2. **Chat** (`chatbot.py` / `app.py`) — embed the user's question, retrieve the
   most relevant chunks, and pass them + conversation history to the LLM via a
   `ConversationalRetrievalChain` (so it supports follow-up questions).

## 2. Project structure

```
rag_chatbot/
├── config.py              # all env-driven settings + provider factories
├── ingest.py               # CLI: build the vector store from documents
├── chatbot.py               # CLI: chat loop
├── app.py                   # Streamlit web UI
├── utils/
│   ├── document_loader.py   # load + split PDFs/text
│   └── vector_store.py      # build/load FAISS or Qdrant
├── data/                    # put your source PDFs/txt here
├── requirements.txt
└── .env.example              # copy to .env and fill in
```

## 3. Setup

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edit .env: pick your providers and add API keys
```

### Option A — Groq (fast, free-tier cloud LLM) — recommended default
Groq only serves the **LLM**, not embeddings, so pair it with a free local
HuggingFace embedding model (no API key needed for embeddings).
Get a key at https://console.groq.com. In `.env`:
```
LLM_PROVIDER=groq
EMBEDDING_PROVIDER=huggingface
GROQ_API_KEY=gsk-...
GROQ_CHAT_MODEL=llama-3.1-8b-instant
```
(`sentence-transformers/all-MiniLM-L6-v2` downloads automatically on first run.)

### Option B — OpenAI (cloud, simplest for a demo)
In `.env`:
```
LLM_PROVIDER=openai
EMBEDDING_PROVIDER=openai
OPENAI_API_KEY=sk-...
```

### Option C — Ollama (fully local, free, no API key)
Install Ollama (https://ollama.com) and pull models:
```bash
ollama pull llama3.1
ollama pull nomic-embed-text
```
In `.env`:
```
LLM_PROVIDER=ollama
EMBEDDING_PROVIDER=ollama
```

You can also mix and match — e.g. `LLM_PROVIDER=groq` with `EMBEDDING_PROVIDER=openai`
if you'd rather use OpenAI's embedding quality with Groq's fast/cheap inference.

### Vector store choice
```
VECTOR_STORE=faiss     # zero setup, local file index — good default
# or
VECTOR_STORE=qdrant    # leave QDRANT_URL empty to use local on-disk Qdrant,
                        # or point QDRANT_URL at a Qdrant Cloud/Docker instance
```
To run Qdrant locally via Docker instead of embedded mode:
```bash
docker run -p 6333:6333 qdrant/qdrant
# then set QDRANT_URL=http://localhost:6333 in .env
```

## 4. Usage

**Step 1 — Add documents.** Drop PDFs/.txt/.md files into `data/`.

**Step 2 — Ingest (build the index):**
```bash
python ingest.py --source_dir ./data
```

**Step 3 — Chat (CLI):**
```bash
python chatbot.py
```

**Or use the web UI:**
```bash
streamlit run app.py
```
The Streamlit app also lets you upload files and ingest directly from the browser.

## 5. How the RAG chain works (for your report)

- `RecursiveCharacterTextSplitter` breaks documents into ~1000-character chunks
  with 150-character overlap, so context isn't cut off mid-idea.
- Each chunk is embedded (OpenAI `text-embedding-3-small` or Ollama
  `nomic-embed-text`) and stored with metadata (source filename, page number).
- At query time, the retriever does a similarity search (`k=4` by default) to
  find the most relevant chunks.
- `ConversationalRetrievalChain` combines chat history + retrieved chunks into a
  prompt, so the bot can handle follow-up questions ("what about section 3?").
- Answers include a **Sources** list citing which file/page the info came from —
  important for showing grounding and avoiding hallucination.

## 6. Suggested assignment write-up sections

1. **Objective** — build a document Q&A chatbot using RAG.
2. **Tech stack** — LangChain, FAISS/Qdrant, OpenAI/Ollama, Streamlit.
3. **Architecture diagram** — use the one above.
4. **Design decisions** — why chunking matters, why overlap, why cite sources,
   trade-offs between FAISS (fast, local, no metadata filtering) vs Qdrant
   (production-grade, supports filtering/scaling/cloud).
5. **Demo** — screenshot of CLI or Streamlit chat with a real PDF, showing an
   answer + cited sources.
6. **Challenges & learnings** — e.g., chunk size tuning, provider swapping,
   handling documents with no relevant answer ("I don't know" behavior).
7. **Possible extensions** — hybrid search (BM25 + vector), re-ranking,
   multi-user sessions, streaming responses, evaluation with RAGAS.

## 7. Troubleshooting

- **`OPENAI_API_KEY is not set`** — add it to `.env`, or switch providers to `ollama`.
- **`No FAISS index found`** — run `python ingest.py` before `chatbot.py`.
- **Ollama connection refused** — make sure `ollama serve` is running and models
  are pulled (`ollama list`).
- **Empty answers / poor retrieval** — try increasing `RETRIEVAL_K` or reducing
  `CHUNK_SIZE` in `.env`, or check that your PDFs contain extractable text
  (scanned/image-only PDFs need OCR first).
